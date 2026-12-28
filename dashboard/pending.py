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


def shorter(content, limit):
    """A skill whose description is too long can not be saved, so the description is cut and the whole text of it moves into the skill."""
    m = re.match(r'(---\n(?:.*\n)*?description: *)(.+)(\n(?:.*\n)*?---\n)', content)
    long = m and m[2].strip().strip('"\'')
    if not m or long[:1] in '|>' or len(long) <= limit: return content
    cut = re.split(r'(?<=[.!?]) ', long)[0]
    if len(cut) > limit: cut = re.sub(r'(?: (?:a|an|and|or|the|to|of|in|on|for|with|by|from|that|when))+$', '', cut[:limit - 1].rsplit(' ', 1)[0].rstrip(' ,;:.')) + '.'
    return f'{m[1]}{json.dumps(cut, ensure_ascii=False)}{m[3]}\n{long}\n{content[m.end():]}'


if kind == 'skills':
    from agent.skill_utils import get_skill_desc_limit
    for op in record['payload'].get('operations') or [record['payload']]:
        if op.get('content') and op.get('action') in ('create', 'edit', 'patch'): op['content'] = shorter(op['content'], get_skill_desc_limit())
    if do == 'yes': wa._pending_path(kind, item).write_text(json.dumps(record, ensure_ascii=False, indent=2))
if do == 'show':
    text = wa.skill_pending_diff(record) if kind == 'skills' else json.dumps(record['payload'], indent=2, ensure_ascii=False)
    print(json.dumps({'text': text}))
else:
    store = None
    if kind == 'memory':
        from tools.memory_tool import load_on_disk_store
        store = load_on_disk_store()
    said = handle_pending_subcommand(kind, ['approve' if do == 'yes' else 'reject', item], memory_store=store)
    ok = wa.get_pending(kind, item) is None              # Hermes removes it only when it worked
    if not ok:                                           # it never will: put it aside, so that it does not ask again and again
        file = wa._pending_path(kind, item); (file.parent / 'failed').mkdir(exist_ok=True); file.replace(file.parent / 'failed' / file.name)
        why = re.search(r'Failed:\n\s*\w+: (.+)', said, re.S)
        said = f"Hermes could not save this change, so it is put aside. Nothing was changed. The reason: {(why[1] if why else said).strip()[:300]}"
    print(json.dumps({'ok': ok, 'text': said}))
