import csv
import io
import json
import os
import subprocess
from pathlib import Path

import pytest


COMMAND = "fedora-service-log-summary"
SAMPLE = Path(__file__).resolve().parents[1] / "examples" / "restart.jsonl"
HEADER = b"scope,service,total_entries,error_entries,unknown_priority_entries\r\n"
EXPECTED = (
    HEADER
    + b"system,worker.service,2,0,1\r\n"
    + b"unattributed,,1,1,0\r\n"
    + b"user,worker.service,3,2,0\r\n"
)


def run(directory, filename="-", data=b""):
    return subprocess.run([COMMAND, filename], cwd=directory, input=data, capture_output=True)


def assert_success(result, expected):
    assert result.returncode == 0, result.stderr
    assert result.stderr == b""
    assert result.stdout == expected


def test_sample_file(tmp_path):
    assert_success(run(tmp_path, SAMPLE), EXPECTED)


def test_sample_stdin(tmp_path):
    assert_success(run(tmp_path, data=SAMPLE.read_bytes()), EXPECTED)


@pytest.mark.parametrize("data", [b"", b"\n \t\r\n"])
def test_empty(tmp_path, data):
    assert_success(run(tmp_path, data=data), HEADER)


@pytest.mark.parametrize("values", [list(range(8)), list("01234567")])
def test_all_priorities(tmp_path, values):
    data = "\n".join(json.dumps({"PRIORITY": value}) for value in values).encode()
    assert_success(run(tmp_path, data=data), HEADER + b"unattributed,,8,4,0\r\n")


def test_unknown_priorities(tmp_path):
    values = [True, False, None, ["3"], {}, 3.0, -1, 8, "8", "", "03", "+3", " 3", "٣"]
    data = "\n".join(json.dumps({"PRIORITY": value}) for value in values).encode()
    assert_success(run(tmp_path, data=data), HEADER + b"unattributed,,14,0,14\r\n")


def test_unit_types_sort_order_and_csv_quoting(tmp_path):
    unusual_name = 'w,é"\r\n.service'
    entries = [
        {"_SYSTEMD_USER_UNIT": "", "_SYSTEMD_UNIT": "z.service"},
        {"_SYSTEMD_USER_UNIT": ["x"], "_SYSTEMD_UNIT": "a.service"},
        {"_SYSTEMD_USER_UNIT": False, "_SYSTEMD_UNIT": {}},
        {"_SYSTEMD_UNIT": ""},
        {"_SYSTEMD_USER_UNIT": unusual_name, "_SYSTEMD_UNIT": "user@1000.service"},
    ]
    data = "\n\n".join(map(json.dumps, entries)).encode()
    result = run(tmp_path, data=data)
    assert result.returncode == 0, result.stderr
    assert result.stderr == b""
    assert list(csv.reader(io.StringIO(result.stdout.decode(), newline="")))[1:] == [
        ["system", "a.service", "1", "0", "1"],
        ["system", "z.service", "1", "0", "1"],
        ["unattributed", "", "2", "0", "2"],
        ["user", unusual_name, "1", "0", "1"],
    ]


@pytest.mark.parametrize("bad,reason", [
    (b"{", b"Expecting property name"),
    (b"[]", b"expected a JSON object"),
    (b"null", b"expected a JSON object"),
    (b'"text"', b"expected a JSON object"),
    (b"0", b"expected a JSON object"),
    (b"true", b"expected a JSON object"),
    (b'{"PRIORITY":NaN}', b"invalid JSON constant"),
    (b'{"MESSAGE":"\xff"}', b"utf-8"),
])
def test_bad_line_discards_report(tmp_path, bad, reason):
    result = run(tmp_path, data=b"{}\n\n" + bad)
    assert result.returncode == 1
    assert result.stdout == b""
    assert result.stderr.startswith(b"fedora-service-log-summary: line 3: ")
    assert reason in result.stderr
    assert b"Traceback" not in result.stderr


def test_large_integer_in_valid_entry(tmp_path):
    data = b'{"MESSAGE_ID":' + b'9' * 5000 + b',"PRIORITY":-0}'
    assert_success(run(tmp_path, data=data), HEADER + b"unattributed,,1,1,0\r\n")


def test_missing_file(tmp_path):
    result = run(tmp_path, "missing.jsonl")
    assert result.returncode == 1
    assert result.stdout == b""
    assert b"missing.jsonl" in result.stderr and b"No such file" in result.stderr


@pytest.mark.skipif(os.geteuid() == 0, reason="root can read a mode-000 file")
def test_permission_denied(tmp_path):
    path = tmp_path / "private.jsonl"
    path.touch(mode=0)
    result = run(tmp_path, path)
    assert result.returncode == 1
    assert result.stdout == b""
    assert b"private.jsonl" in result.stderr and b"Permission denied" in result.stderr
