# Fedora Service Log Summary

After a restart, find the services that logged errors and keep the original entries for inspection. As your normal user, export the current boot and summarize it. The report covers the journal entries your account can read.

```sh
journalctl -b --output=json --no-pager > boot.jsonl
fedora-service-log-summary boot.jsonl
```

The command also reads a pipe with `fedora-service-log-summary -`. Input is UTF-8 with one JSON object per line. Blank lines are skipped. Invalid input produces a diagnostic with the line number and leaves standard output empty.

Every object counts once. A nonempty string in `_SYSTEMD_USER_UNIT` takes precedence over `_SYSTEMD_UNIT`. If neither field is a nonempty string, the service name is blank and the scope is `unattributed`. Priority accepts the integers 0 through 7 and their single ASCII digit strings. Priorities 0 through 3 count as errors. Missing and invalid priorities count as unknown. The CSV is sorted by scope, then service name.

## Six-entry example

Run `fedora-service-log-summary examples/restart.jsonl` to summarize the synthetic export.

```csv
scope,service,total_entries,error_entries,unknown_priority_entries
system,worker.service,2,0,1
unattributed,,1,1,0
user,worker.service,3,2,0
```

## Repeat the journal demo

Use a normal Fedora user session with a running systemd user manager and permission to read its journal. On Fedora Cloud, your account may need membership in `systemd-journal` and a fresh login. Run the block from a writable directory. It creates a new service, log tag and export filename each time.

```sh
probe="fsl-$(cat /proc/sys/kernel/random/uuid)"
systemd-run --user --wait --collect --unit="$probe.service" \
    -p "SyslogIdentifier=$probe" -p StandardOutput=journal -p SyslogLevelPrefix=yes \
    /bin/sh -c 'printf "<6>queue started\n<3>job failed\n"; sleep 1'
journalctl --user -b --no-pager -o json \
    "_SYSTEMD_USER_UNIT=$probe.service" "SYSLOG_IDENTIFIER=$probe" > "$probe.jsonl"
fedora-service-log-summary "$probe.jsonl"
```

Open that run's JSON file to check the two messages. `queue started` has priority 6 and `job failed` has priority 3. The CSV should have one user-service row with 2 entries, 1 error and 0 unknown priorities. Both filters must match, so service-manager messages are excluded.

## Install the release on Fedora 45

Download the RPM and checksum from the [release](https://github.com/RoLBester/fedora-service-log-summary/releases/tag/v1.0.1). In the download directory, run

```sh
sha256sum -c SHA256SUMS
sudo dnf install ./fedora-service-log-summary-1.0.1-1.fc45.noarch.rpm
fedora-service-log-summary /usr/share/doc/fedora-service-log-summary/restart.jsonl
```

## Test a source checkout

Use the supported system Python 3.15 shipped with Fedora 45 for a new checkout. The installed command uses only the standard library. Python 3.10 is the oldest version tested for compatibility. It reached upstream end of life in October 2026. [Python version status](https://devguide.python.org/versions/)

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install . pytest
python -m pytest -q
fedora-service-log-summary examples/restart.jsonl
deactivate
```

## Build the RPM

In a disposable Fedora 45 build VM, install the tools and grant your build account access to Mock.

```sh
sudo dnf install git mock
sudo usermod -aG mock "$(id -un)"
```

Sign out and back in so the new group takes effect. From a clean checkout of v1.0.1, build the source RPM and then the binary RPM.

```sh
target="fedora-45-$(uname -m)"
mkdir -p build/sources build/srpm build/rpm
git archive --format=tar.gz --prefix=fedora-service-log-summary-1.0.1/ \
    -o build/sources/fedora-service-log-summary-1.0.1.tar.gz HEAD
mock -r "$target" --buildsrpm --spec packaging/fedora-service-log-summary.spec \
    --sources build/sources --resultdir "$PWD/build/srpm"
mock -r "$target" --rebuild build/srpm/*.src.rpm --resultdir "$PWD/build/rpm"
```

Install `build/rpm/fedora-service-log-summary-1.0.1-1.fc45.noarch.rpm` with DNF on Fedora 45. The RPM uses Fedora's system Python.
