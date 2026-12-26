#!/bin/bash
# Connects Octavian (a Hermes profile) to his own Discord bot, locked to the bot's owner.
# The token is typed in hidden, checked with Discord, and saved only in Octavian's private .env.
set -euo pipefail
P="$HOME/.hermes/profiles/octavian"
ENVF="$P/.env"
API="https://discord.com/api/v10"
die(){ echo; echo "STOPPED: $1"; exit 1; }

command -v hermes >/dev/null || die "I can't find the hermes command."
[ -d "$P" ] || die "Octavian's profile doesn't exist yet. Run: hermes profile create octavian"
echo "Hermes: $(hermes --version 2>&1 | head -1)"
head -1 "$P/SOUL.md" 2>/dev/null | grep -q Octavian || die "Octavian's SOUL.md isn't linked."

printf "Paste Octavian's bot token, then press Enter (nothing will show): "
IFS= read -rs TOKEN </dev/tty; echo
TOKEN="$(printf %s "$TOKEN" | tr -d '[:space:]"'"'")"
[ -n "$TOKEN" ] || die "No token was pasted."

# The header goes in through stdin so the token never appears in the process list.
ask(){ printf 'header = "Authorization: Bot %s"\n' "$TOKEN" | curl -sS -f -K - "$API/$1" 2>/dev/null; }
APP="$(ask oauth2/applications/@me)" || die "Discord rejected that token. Reset it and try again."
field(){ printf %s "$APP" | /usr/bin/python3 -c 'import json,sys
d=json.load(sys.stdin)
print(d["id"] if sys.argv[1]=="app" else ("" if d.get("team") else d["owner"]["id"]))
if sys.argv[1]!="app": print(d["owner"]["username"])' "$1"; }
OWNER_ID="$(field owner | sed -n 1p)"; OWNER="$(field owner | sed -n 2p)"
[[ "$OWNER_ID" =~ ^[0-9]{15,}$ ]] || die "Couldn't work out who owns the bot."
echo "Token works. Only $OWNER will be able to talk to him."

umask 077
touch "$ENVF"; TMP="$(mktemp "$P/.env.XXXXXX")"
grep -vE '^(DISCORD_BOT_TOKEN|DISCORD_ALLOWED_USERS|DISCORD_ALLOW_ALL_USERS|GATEWAY_ALLOW_ALL_USERS)=' "$ENVF" > "$TMP" || true
[ -s "$TMP" ] && [ -n "$(tail -c1 "$TMP")" ] && echo >> "$TMP"
printf 'DISCORD_BOT_TOKEN=%s\nDISCORD_ALLOWED_USERS=%s\n' "$TOKEN" "$OWNER_ID" >> "$TMP"
chmod 600 "$TMP"; mv "$TMP" "$ENVF"; unset TOKEN APP
echo "Saved, readable only by you."

echo "Turning on approval for memory and skill changes..."
hermes -p octavian config set memory.write_approval true || echo "  Couldn't set memory approval."
hermes -p octavian config set skills.write_approval true || echo "  Couldn't set skill approval."

echo "Waiting 40 seconds for him to wake up..."
sleep 40
echo "--- Hermes gateway"; hermes gateway status 2>&1 | tail -15 || true
echo "--- Octavian"; hermes -p octavian gateway status 2>&1 | tail -15 || true
echo; echo "Done. DM Octavian on Discord."
