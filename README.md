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

## Install the release on Fedora 45

Download the RPM and checksum from the [release](https://github.com/RoLBester/fedora-service-log-summary/releases/tag/v1.0.0). In the download directory, run

```sh
sha256sum -c SHA256SUMS
sudo dnf install ./fedora-service-log-summary-1.0.0-1.fc45.noarch.rpm
fedora-service-log-summary /usr/share/doc/fedora-service-log-summary/restart.jsonl
```

## Test a source checkout

From the checkout root, use Python 3.10 or newer. The installed command uses only the standard library.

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

Sign out and back in so the new group takes effect. From a clean checkout of v1.0.0, build the source RPM and then the binary RPM.

```sh
target="fedora-45-$(uname -m)"
mkdir -p build/sources build/srpm build/rpm
git archive --format=tar.gz --prefix=fedora-service-log-summary-1.0.0/ \
    -o build/sources/fedora-service-log-summary-1.0.0.tar.gz HEAD
mock -r "$target" --buildsrpm --spec packaging/fedora-service-log-summary.spec \
    --sources build/sources --resultdir "$PWD/build/srpm"
mock -r "$target" --rebuild build/srpm/*.src.rpm --resultdir "$PWD/build/rpm"
```

Install `build/rpm/fedora-service-log-summary-1.0.0-1.fc45.noarch.rpm` with DNF on Fedora 45. The RPM uses Fedora's system Python.
