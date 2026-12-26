"""Octavian's messages to Myst's phone, through his Discord bot. A question gets a check mark and a cross to tap.
Only a tap by Myst's own account counts, and no AI reads or gives the answer."""
import json, os, re, urllib.parse, urllib.request
from pathlib import Path

ENV = Path(os.environ.get('OCTAVIAN_ENV', Path.home() / '.hermes/profiles/octavian/.env'))
API = os.environ.get('OCTAVIAN_DISCORD', 'https://discord.com/api/v10')
YES, NO = '✅', '❌'
_room = None


def value(name):
    m = re.search(rf'^{name}=["\']?([^"\'\s]+)', ENV.read_text(), re.M)
    if not m: raise RuntimeError(f'{name} is not set')
    return m[1]


def call(method, path, body=None):
    r = urllib.request.Request(API + path, method=method, data=None if body is None else json.dumps(body).encode(),
                               headers={'Authorization': f"Bot {value('DISCORD_BOT_TOKEN')}", 'Content-Type': 'application/json', 'User-Agent': 'DiscordBot (local, 1)'})
    with urllib.request.urlopen(r, timeout=20) as answer:
        text = answer.read()
        return json.loads(text) if text else None


def myst(): return value('DISCORD_ALLOWED_USERS').split(',')[0]


def tell(text):
    global _room
    _room = _room or call('POST', '/users/@me/channels', {'recipient_id': myst()})['id']
    return call('POST', f'/channels/{_room}/messages', {'content': text[:1990], 'allowed_mentions': {'parse': []}})['id']


def ask(text):
    id = tell(f'{text[:1900]}\n\n{YES} yes   {NO} no')
    for mark in (YES, NO): call('PUT', f'/channels/{_room}/messages/{id}/reactions/{urllib.parse.quote(mark)}/@me')
    return id


def answer(id):
    """'yes', 'no' or None. If he tapped both, it is a no."""
    tapped = lambda mark: any(u['id'] == myst() for u in call('GET', f'/channels/{_room}/messages/{id}/reactions/{urllib.parse.quote(mark)}'))
    return 'no' if tapped(NO) else 'yes' if tapped(YES) else None


def close(id, how):
    call('POST', f'/channels/{_room}/messages', {'content': how, 'message_reference': {'message_id': id, 'fail_if_not_exists': False}, 'allowed_mentions': {'parse': []}})
