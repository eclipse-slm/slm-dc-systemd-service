# SLM systemd service capability (slm-dc-systemd-service)

Deployment capability of [Eclipse SLM](https://github.com/eclipse-slm/slm): deploys a **file archive** (script, binary,
configuration; deployment type `FILE_ARCHIVE`, `tar.gz` or `zip`) to a Linux resource and runs it as a **systemd
service**: restarted on failure, logs in the journal, versioned releases. It is generic: what the archive contains and
how it is started is defined by the service offering, not by this capability.

* **Install** (`install.yml`): checks that the host runs systemd, creates the base directory (`/opt/slm-service`) and
  switches the journal to persistent storage if `persistent_journal` is true (default false: the journal must not grow unnoticed on a small SD card).
* **Deploy / Update** (`deploy.yml`, both actions run the same playbook; a rollback is a deployment of the older
  version by the SLM): the archive is downloaded **on the controller** (the job container) with the pre-signed URL and
  verified against `artifact_sha256`, copied to the host and extracted to
  `<base_dir>/<unit_name>/releases/<service_version>/` (always extracted again, owned by root). `current` is a link to
  the active release, the unit `/etc/systemd/system/<unit_name>.service` (`Restart=always`) and, with `service_env`, the
  private environment file `/etc/slm-service/<unit_name>.env` (mode 0600) are written and the service restarted. A
  record `/etc/slm-service/instances/<service_id>.json` names the unit and directory of the instance: the SLM passes the
  `variables` of the offering to DEPLOY and UPDATE only, so UNDEPLOY and CHECK find their unit through the record
  (without a record they fail instead of guessing). The job **fails
  if the unit is not active** after `start_grace_seconds`; there is no local rollback, the SLM decides. The newest
  `keep_releases` releases (default 3) are kept as a cache.
* **Check** (`check.yml`, action `CHECK`, parameters from the offering's `postDeploymentCheck`): the unit is active;
  `check_type: tcp` additionally sends `check_send` to `check_host:check_port` from the controller and expects
  `check_expect` (regular expression) in the answer. Use no TCP probe for a service that accepts only one client.
* **Undeploy** (`undeploy.yml`): stops and removes the unit and the `current` link; the releases stay unless
  `purge_releases: true`.
* **Uninstall** (`uninstall.yml`): removes all units written by this capability (marker line) and the base directory.

## Variables

From the SLM (type `FILE_ARCHIVE`): `service_id`, `service_name`, `service_version` (release directory; default the
first 12 characters of the sha256), `artifact_sha256`, `archive_type`, secret `slm_secrets.params.artifact_url`.

From the offering (`variables` of the deployment definition, passed unchanged):

| Variable | Default | Meaning |
|---|---|---|
| `exec_start` | required | command line of the service (absolute executable; the working directory is `current`) |
| `unit_name` | `<service_name>-<first 8 characters of service_id>` | name of the unit and of the directory below `base_dir` (one per service on a host) |
| `base_dir` | `/opt/slm-service` | |
| `run_user`, `run_group` | `root`, primary group | user of the service; the extracted files belong to it |
| `service_env` | none | map of environment variables |
| `restart_sec` | 5 | |
| `keep_releases` | 3 | |
| `start_grace_seconds` | 3 | wait before the state of the unit is checked |
| `preserve_paths` | none | directories (outside of the releases) that are created for `run_user`, e.g. for data |
| `rc_local_remove_pattern` | derived from `exec_start` | regular expression: matching lines are removed from `/etc/rc.local` (a backup is kept) and processes matching it are stopped, so an earlier start outside of systemd does not block the port or the device. Default: the name of the script or program of `exec_start` (first word that is no option and no interpreter such as `python3`), anchored at word boundaries; needs `pkill`/`pgrep` (procps) |
| `stop_existing_pattern` | `rc_local_remove_pattern` | pattern for `pkill -f` only |
| `legacy_start_cleanup` | `true` | `false` switches the removal of an earlier start (rc.local, running process) off |
| `purge_releases` | `false` | undeploy: delete the releases too |

Check parameters: `check_type`, `check_host`, `check_port`, `check_send`, `check_expect`, `check_timeout`.

## Targets

`tasks/python.yml` first picks a Python that the ansible-core of the job supports and sets `ansible_python_interpreter`
for it (an `ansible_python_interpreter` of the inventory is kept): with ansible-core 2.16 `python3.12` ... `python3.6`,
then `python2.7`; from 2.17 on `python3.14` ... `python3.9`. The system `python3` of old devices (3.4 on Raspbian 8, 3.5 on
Raspbian 9) is supported by no ansible-core.

The capability has two execution environments, the SLM picks one per device from the `images` list of every action in
`capability.json` (`requires.python`: the device has an interpreter in one of the ranges; the plain `image` is the
fallback):

| Image | Dockerfile | ansible-core | Targets |
|---|---|---|---|
| `ghcr.io/eclipse-slm/ansible-ee-systemd-service` | `execution-environment/` (FROM `ee-base:2.22-1`) | 2.22 | Python >= 3.9 |
| `ghcr.io/eclipse-slm/ansible-ee-systemd-service-legacy` | `execution-environment-legacy/` (FROM `ee-base:2.16-1`) | 2.16 | Python 2.7 and 3.6 - 3.8 |

The playbooks use `ansible.builtin` only. The target needs one of these Pythons (for Python 3.4 set
`ansible_python_interpreter` to an installed `python2.7`), systemd and, for `tar.gz`, `tar` (for `zip` `unzip`). Unit
directives are limited to those of systemd 215 (Debian 8). `tcp_probe.py` runs on the controller.

## Tests

`molecule test -s container` (see `.github/workflows/molecule.yml`): install, deploy of version 1, update to version 2,
check (core variables and rule parameters only), rollback by deploying version 1 again, undeploy (core variables only), uninstall in a systemd container of Debian 12/13 and
Ubuntu 22.04/24.04/26.04, including an earlier start of the script by `/etc/rc.local` that deploy has to remove. The target-side tasks were also run against Debian 8 and 9 containers with the system Python 3.4/3.5 and Python 2.7 and
against Python 3.6 containers, without the systemd steps: the old systemd versions do not run in containers on cgroup
v2 hosts.
