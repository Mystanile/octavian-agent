"""Octavian may use Mac apps freely. In apps that message people, move money or hold security settings, each act asks Myst first.
setup-freedom.py installs this. The general rules for commands and web pages are in approvals.smart_policy, in the profile's config.yaml."""
import re

CAREFUL = re.compile(r'messages|mail|whatsapp|telegram|discord|slack|signal|messenger|teams|outlook|facetime|zoom|instagram|wallet|bank|stocks|app ?store|system (settings|preferences)|keychain|passwords|screen sharing', re.I)
ACTS = {'click', 'double_click', 'right_click', 'middle_click', 'drag', 'type', 'key', 'set_value'}
_app = {}                                    # the app each conversation looked at last: later clicks go there


def check(tool_name, args=None, task_id='', session_id='', **_):
    if tool_name != 'computer_use': return None
    args, chat = args or {}, session_id or task_id
    if args.get('app'): _app[chat] = str(args['app'])
    app = _app.get(chat, '')
    if args.get('action') not in ACTS: return None
    if app and app.lower() not in ('screen', 'desktop') and not CAREFUL.search(app): return None
    what = str(args.get('text') or args.get('keys') or args.get('value') or args.get('element') or '')[:300]
    return {'action': 'approve', 'message': f"{args['action']} in {app or 'an app he did not name'}: {what}", 'rule_key': 'careful-app'}


def register(ctx): ctx.register_hook('pre_tool_call', check)
