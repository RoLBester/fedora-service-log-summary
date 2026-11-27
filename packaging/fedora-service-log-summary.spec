Name:           fedora-service-log-summary
Version:        1.0.1
Release:        1%{?dist}
Summary:        Count journal entries and errors by system or user service
License:        MIT
URL:            https://github.com/RoLBester/fedora-service-log-summary
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
BuildArch:      noarch
BuildRequires:  python3-devel
BuildRequires:  python3-pytest

%description
Read newline-delimited journalctl JSON and write CSV counts for each user
or system service. Each row includes the number of entries with an error
priority and the number with an unknown priority.

%prep
%autosetup

%generate_buildrequires
%pyproject_buildrequires

%build
%pyproject_wheel

%install
%pyproject_install
%pyproject_save_files -l fedora_service_log_summary

%check
%pytest

%files -f %{pyproject_files}
%doc README.md examples/restart.jsonl
%{_bindir}/%{name}

%changelog
* Fri Nov 27 2026 RoLBester <89691967+RoLBester@users.noreply.github.com> - 1.0.1-1
- Document a repeatable journal demo and source setup on Fedora 45.

* Fri Nov 27 2026 RoLBester <89691967+RoLBester@users.noreply.github.com> - 1.0.0-1
- Package the journal export summary command.
