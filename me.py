"""What is personal stays out of the code: ~/.octavian/me.json, on top of the stand-ins in me.example.json."""
import json, os, re
from pathlib import Path
from promises import home

ME = json.loads(Path(__file__).with_name("me.example.json").read_text())
try: ME |= json.loads(Path(os.environ.get("OCTAVIAN_ME") or home() / ".octavian/me.json").read_text())
except FileNotFoundError: pass
def any_of(words): return "(?:" + "|".join(map(re.escape, words)) + ")" if words else "(?!)"      # an empty list fits nothing
NEVER = re.compile(rf"\b{any_of(ME['never_apply'])}\b", re.I)
