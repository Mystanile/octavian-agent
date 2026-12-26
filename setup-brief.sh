#!/bin/bash
# Gives Octavian his morning brief: Gmail + Google Calendar, posted in #morning-brief.
# Secrets are typed in hidden and stored in the Mac keychain, never in a file.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
mine(){ python3 -c 'import json,os,sys; print(json.load(open(os.path.expanduser("~/.octavian/me.json"))).get(sys.argv[1], ""))' "$1"; }
[ -f "$HOME/.octavian/me.json" ] || { echo "First copy me.example.json to ~/.octavian/me.json and fill it in."; exit 1; }
USER_EMAIL="$(mine email)"; CHANNEL="$(mine brief_channel)"
NAME="octavian-morning-brief"
P="$HOME/.hermes/profiles/octavian"
VENV="$P/brief-venv"
die(){ echo; echo "STOPPED: $1"; exit 1; }
hide(){ printf "%s" "$1"; IFS= read -rs REPLY </dev/tty; echo; REPLY="$(printf %s "$REPLY" | tr -d '[:space:]')"; }
# security -i reads the command from stdin, so the secret never shows in the process list.
keep(){ printf 'add-generic-password -U -s "%s" -a "%s" -w "%s"\n' "$1" "$USER_EMAIL" "$2" | security -i >/dev/null || die "Couldn't save to the keychain."; }
have(){ security find-generic-password -s "$1" -a "$USER_EMAIL" >/dev/null 2>&1; }

[ -d "$P" ] || die "Octavian's profile is missing."
echo "1/5 Installing the calendar reader..."
PY="$(command -v python3.13 || command -v python3.12 || command -v python3.11 || command -v python3)"
[ -x "$VENV/bin/python" ] || "$PY" -m venv "$VENV"
"$VENV/bin/python" -m pip install -q --disable-pip-version-check recurring-ical-events icalendar || die "Couldn't install the calendar reader."
mkdir -p "$P/scripts"; cp "$HERE/morning_brief.py" "$HERE/promises.py" "$HERE/me.py" "$HERE/me.example.json" "$P/scripts/"; chmod 700 "$P/scripts/morning_brief.py"

echo "2/5 Gmail"
if have octavian-gmail && [ "${1:-}" != "--reset" ]; then echo "  Already saved. (Run with --reset to replace it.)"; else
  hide "  Paste the 16-letter Google app password (hidden), then Enter: "
  [[ "$REPLY" =~ ^[A-Za-z]{16}$ ]] || die "That isn't a 16-letter app password. Your normal Google password won't work here."
  keep octavian-gmail "$REPLY"
fi

echo "3/5 Calendars"
if have octavian-calendars && [ "${1:-}" != "--reset" ]; then echo "  Already saved. (Run with --reset to replace them.)"; else
  URLS=""; N=1
  while :; do
    hide "  Paste secret iCal address #$N (hidden), or just press Enter if you're done: "
    [ -n "$REPLY" ] || break
    if [[ "$REPLY" =~ ^https://calendar\.google\.com/calendar/ical/[^/\"]+/private-[A-Za-z0-9]+/basic\.ics$ ]]; then
      URLS="$URLS $REPLY"; echo "    Got it."; N=$((N+1))
    else echo "    That isn't a Google 'Secret address in iCal format'. Try again."; fi
  done
  [ -n "$URLS" ] || die "No calendars added."
  keep octavian-calendars "${URLS# }"
fi
unset REPLY URLS

echo "4/5 Testing both..."
OUT="$("$VENV/bin/python" "$P/scripts/morning_brief.py" --check)" && OK=1 || OK=0
printf '%s\n' "$OUT" | grep -E 'FAILED|PROBLEM' || true
[ "$OK" = 1 ] || die "Fix the line above, then run: bash $0 --reset"
echo "  Works: $(printf '%s\n' "$OUT" | grep -cE '^- \[' || true) emails, $(printf '%s\n' "$OUT" | grep -cE '^- [A-Z][a-z]{2} [A-Z]' || true) events."
unset OUT

echo "5/5 Scheduling it for 8:00 every morning..."
if hermes -p octavian cron list 2>/dev/null | grep -q "$NAME"; then echo "  Already scheduled."; else
  MADE="$(hermes -p octavian cron create "0 8 * * *" "$(cat "$HERE/brief-prompt.txt")" --name "$NAME" \
    --script morning_brief.py --interpreter "$VENV/bin/python" --timezone America/Toronto --deliver "discord:$CHANNEL" 2>&1)" \
    || { echo "$MADE"; die "Hermes wouldn't create the schedule."; }
  echo "$MADE"
  ID="$(printf '%s' "$MADE" | grep -oE '\b[0-9a-f]{12}\b' | head -1 || true)"
  if [ -n "$ID" ]; then echo "  Sending one now as a test..."; hermes -p octavian cron run "$ID" 2>&1 | tail -5 || true; fi
fi
echo; echo "Done. Check #morning-brief in a minute or two."
