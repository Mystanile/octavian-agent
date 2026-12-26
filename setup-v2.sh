#!/bin/bash
# Adds Octavian's promise list, evening check-in and critic.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
P="$HOME/.hermes/profiles/octavian"; PY="$P/brief-venv/bin/python"
die(){ echo; echo "STOPPED: $1"; exit 1; }
[ -x "$PY" ] || die "Run setup-brief.sh first."

echo "1/4 Installing the scripts..."
for f in me.py me.example.json morning_brief.py promises.py evening_checkin.py critic.py; do cp "$HERE/$f" "$P/scripts/$f"; chmod 700 "$P/scripts/$f"; done

echo "2/4 Finding your DMs with Octavian..."
val(){ grep -E "^$1=" "$P/.env" | tail -1 | cut -d= -f2- | tr -d "\"' "; }
ME="$(val DISCORD_ALLOWED_USERS)"; [[ "$ME" =~ ^[0-9]{15,}$ ]] || die "Couldn't find your Discord ID in Octavian's settings."
DM="$(printf 'header = "Authorization: Bot %s"\nheader = "Content-Type: application/json"\ndata = "{\\"recipient_id\\":\\"%s\\"}"\n' "$(val DISCORD_BOT_TOKEN)" "$ME" \
  | curl -sS -f -m 30 -K - https://discord.com/api/v10/users/@me/channels | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["id"])')" || die "Discord wouldn't open the DM."
[ -n "$DM" ] || die "Discord didn't return a DM channel."
echo "  Found."

echo "3/4 Scheduling..."
JOBS="$(hermes -p octavian cron list 2>/dev/null || true)"
add(){ # name, schedule, prompt file, script
  if grep -q "$1" <<<"$JOBS"; then echo "  $1: already scheduled."; return; fi
  OUT="$(hermes -p octavian cron create "$2" "$(cat "$HERE/$3")" --name "$1" --script "$4" --interpreter "$PY" \
    --timezone America/Toronto --deliver "discord:$DM" 2>&1)" || { echo "$OUT"; die "Hermes wouldn't schedule $1."; }
  echo "  $1: scheduled ($2). $(grep -oE '[0-9a-f]{12}' <<<"$OUT" | head -1 || true)"
}
add octavian-evening-checkin "30 21 * * *" evening-prompt.txt evening_checkin.py
echo "4/4 Testing the critic..."
RC=0; OUT="$("$PY" "$P/scripts/critic.py" test)" || RC=$?
if grep -q "no Gemini key" <<<"$OUT"; then
  echo "  No Gemini key found in Hermes. Get one at https://aistudio.google.com/apikey"
  echo "  Paste it below twice (it stays hidden and goes in your Mac keychain):"
  security add-generic-password -U -s octavian-gemini -a critic -w || die "The keychain didn't save it."
  RC=0; OUT="$("$PY" "$P/scripts/critic.py" test)" || RC=$?
fi
echo "  $OUT"
[ "$RC" = 0 ] || echo "  Everything else is running. Only the critic needs fixing."
echo; echo "Done."
