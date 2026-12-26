#!/bin/sh
# Gives NVIDIA NOCA the model it thinks with. Make a free key at https://build.nvidia.com (Settings, API Keys), then run this and paste it here.
# The key goes into this Mac's Keychain. Never paste it in a chat.
set -eu
export PATH="$HOME/.local/bin:$PATH" DOCKER_HOST="unix://$HOME/.colima/default/docker.sock"
PLAN="${PLAN:-nvidia/nemotron-3.5-super-vl-120b-a12b}" SEE="${SEE:-nvidia/nemotron-3.5-super-vl-120b-a12b}"
key() { /usr/bin/security find-generic-password -s octavian-nvidia -a noca -w 2>/dev/null; }
if [ "${1:-}" = key ] || ! key >/dev/null; then
  [ -t 0 ] || { echo "Run this in a terminal yourself, so that you can paste the key."; exit 1; }
  stty -echo; printf 'NVIDIA API key (nothing shows while you paste): '; read -r K; stty echo; echo
  case "$K" in nvapi-*) ;; *) echo "That does not look like an NVIDIA key. Nothing was saved."; exit 1;; esac
  printf 'add-generic-password -U -s octavian-nvidia -a noca -w %s\n' "$K" | /usr/bin/security -i; unset K
fi
colima status >/dev/null 2>&1 || colima start
[ "$(limactl list desk --format '{{.Status}}')" = Running ] || limactl start desk --tty=false
noca gateway start
noca vm services start desk || true
NVIDIA_API_KEY="$(key)"; export NVIDIA_API_KEY
noca router provider list 2>/dev/null | grep -q octavian || noca router provider create --name octavian --type nvidia --base-url https://integrate.api.nvidia.com --from-existing
noca router route list 2>/dev/null | grep -q noca/planning || noca router route add --alias noca/planning --provider octavian --model "$PLAN" --timeout 600
noca router route list 2>/dev/null | grep -q noca/general || noca router route add --alias noca/general --provider octavian --model "$SEE" --timeout 600
noca router stop >/dev/null 2>&1 || true; noca router start; noca router status
echo "His computer can think now. Try: ask Octavian to do something on his own computer."
