"""What Octavian remembers about Myst: his own memory files in Hermes, and what he added to the Inbox of the vault. Myst can correct or delete each line."""
import os, re, threading
from pathlib import Path

import side

INBOX = Path(os.environ.get('OCTAVIAN_INBOX', side.HOME / 'Brain/Inbox.md'))
_lock = threading.Lock()


def files(): return {'you': side.PROFILE / 'memories/USER.md', 'notes': side.PROFILE / 'memories/MEMORY.md', 'inbox': INBOX}


def lines(kind, text):
    if kind == 'inbox': return [m[1] for m in re.finditer(r'^- (.*\(from Octavian\))\s*$', text, re.M)]
    return [p.strip() for p in re.split(r'\n?§\n?', text) if p.strip()]          # Hermes puts § between the things it remembers


def show(): return [{'where': kind, 'text': t} for kind, f in files().items() if f.exists() for t in lines(kind, f.read_text())]


def change(where, old, new):
    """Replaces one remembered thing, or deletes it when new is empty."""
    file = files().get(where)
    new = re.sub(r'\s*\n\s*', ' ', new).replace('§', '').strip()[:2000]
    with _lock:
        text = file.read_text() if file and file.exists() else ''
        if old not in lines(where, text): return {'gone': True}
        if where == 'inbox':
            if new and not new.endswith('(from Octavian)'): new += ' (from Octavian)'
            text = text.replace(f'- {old}\n', f'- {new}\n' if new else '', 1) if f'- {old}\n' in text else text.replace(f'- {old}', f'- {new}' if new else '', 1)
        else: text = '\n§\n'.join(n for t in lines(where, text) if (n := new if t == old else t))
        part = file.with_suffix('.part'); part.write_text(text); part.chmod(file.stat().st_mode & 0o777); part.replace(file)
    return {'ok': True}
