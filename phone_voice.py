#!/usr/bin/env python3
"""His own ears and voice on the phone. Hermes runs this for every spoken message: phone_voice.py hear|speak <in> <out>.
The dashboard does the work, because its speech models are loaded already. Nothing leaves this Mac except what Discord carries."""
import socket, sys
from pathlib import Path

do, source, target = sys.argv[1:4]
with socket.socket(socket.AF_UNIX) as s:
    s.settimeout(120); s.connect(str(Path.home() / '.octavian/speech.sock'))
    data = Path(source).read_bytes(); s.sendall(f'{do} {len(data)}\n'.encode() + data)
    got = b''.join(iter(lambda: s.recv(65536), b''))
if got[:2] != b'ok' or do not in ('hear', 'speak'): sys.exit(f'It did not work: {got[2:80].decode(errors="replace") or "no answer"}')
Path(target).write_bytes(got[2:])
