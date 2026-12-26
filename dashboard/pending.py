"""Shows, applies or drops one change Octavian wants to make to his own notes or skills. Uses Hermes's own code, so its checks still apply.
Run with Hermes's Python: pending.py show|yes|no memory|skills ID"""
import json, re, sys

sys.dont_write_bytecode = True
do, kind, item = sys.argv[1:]
assert do in ('show', 'yes', 'no') and kind in ('memory', 'skills') and re.fullmatch(r'[0-9a-f]{4,32}', item)
from approval import write_approval as wa
from hermes_cli.write_approval_commands import handle_pending_subcommand

record = wa.get_pending(kind, item)
if not record: print(json.dumps({'gone': True})); sys.exit()
if do == 'show':
    text = wa.skill_pending_diff(record) if kind == 'skills' else json.dumps(record['payload'], indent=2, ensure_ascii=False)
    print(json.dumps({'text': text}))
else:
    store = None
    if kind == 'memory':
        from tools.memory_tool import load_on_disk_store
        store = load_on_disk_store()
    said = handle_pending_subcommand(kind, ['approve' if do == 'yes' else 'reject', item], memory_store=store)
    print(json.dumps({'ok': wa.get_pending(kind, item) is None, 'text': said}))      # Hermes removes it only when it worked
