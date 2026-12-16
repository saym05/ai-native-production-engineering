#!/usr/bin/env bash
# Read-only checks for a fresh host. Leave network and SSH changes to the operator.
set -euo pipefail
case "${1:-}" in
  reduced) cpu=4; ram=7500; disk=65 ;;
  recommended) cpu=8; ram=15000; disk=105 ;;
  *) echo 'Usage: preflight.sh reduced|recommended' >&2; exit 2 ;;
esac
fail() { echo "$1" >&2; exit 1; }
[[ $(uname -sm) == 'Linux x86_64' ]] || fail 'Requires Linux amd64'
# shellcheck source=/dev/null
. /etc/os-release
[[ $ID == ubuntu && $VERSION_ID == 24.04 ]] || fail 'Requires Ubuntu 24.04'
for tool in curl sha256sum ss python3 systemctl timedatectl; do
  command -v "$tool" >/dev/null || fail "Missing $tool"
done
python3 -c 'import yaml'
[[ -d /run/systemd/system && -f /sys/fs/cgroup/cgroup.controllers ]] || fail 'Requires systemd and cgroup v2'
grep -qw memory /sys/fs/cgroup/cgroup.controllers || fail 'No memory controller'
[[ $(timedatectl show -p NTPSynchronized --value) == yes ]] || fail 'Synchronize time first'
(( $(nproc) >= cpu )) || fail "Need $cpu vCPU"
(( $(awk '/^MemTotal:/{print int($2/1024)}' /proc/meminfo) >= ram )) || fail "Need $ram MiB usable RAM"
(( $(df -Pk /var/lib | awk 'END {print $4}') >= disk*1024*1024 )) || fail "Need $disk GiB free for K3s"
[[ $(wc -l < /proc/swaps) -eq 1 ]] || fail 'Disable swap before bootstrap'
listeners=$(ss -Hln 'sport = :80 or sport = :443 or sport = :6443')
[[ -z $listeners ]] || fail 'Ports 80, 443 and 6443 must be free'
[[ ! -e /etc/rancher/k3s && ! -e /var/lib/rancher/k3s && ! -e /usr/local/bin/k3s ]] || fail 'Existing K3s state, inspect manually'
echo "Fresh-host checks passed for $1"
