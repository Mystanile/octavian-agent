#!/usr/bin/env python3
"""Lets programs on this Mac talk to Octavian through Hermes. Safe to run again.

It adds a random API_SERVER_KEY to two private files, and never prints the keys:
- ~/.hermes/.env: the shared gateway. Its key switches on the local listener, 127.0.0.1:8642.
- ~/.hermes/profiles/octavian/.env: Octavian's own key. The dashboard uses only this one.
Then restart the gateway: hermes -p octavian gateway restart
To undo it: delete the API_SERVER_KEY line from both files and restart.
"""
import os, re, secrets, shutil, time
from pathlib import Path

H = Path.home() / '.hermes'
for env in (H / '.env', H / 'profiles/octavian/.env'):
    text = env.read_text()
    if re.search(r'^\s*(export\s+)?API_SERVER_KEY\s*=\s*\S', text, re.M):
        print(f'{env}: has a key already, not changed')
        continue
    backup = env.with_name(f".env.bak-before-dashboard-{time.strftime('%Y%m%d-%H%M%S')}")
    os.close(os.open(backup, os.O_CREAT | os.O_EXCL, 0o600))   # private before anything is in it
    shutil.copyfile(env, backup)
    with env.open('a') as f:
        f.write(('' if text.endswith('\n') or not text else '\n')
                + f'\n# Octavian dashboard, local access only\nAPI_SERVER_KEY={secrets.token_hex(32)}\n')
    env.chmod(0o600)
    print(f'{env}: key added, backup in {backup.name}')
