"""Facts for Octavian's evening check-in: open promises, and what he caught or missed today."""
from datetime import datetime
from morning_brief import TZ
import promises

now = datetime.now(TZ)
print(f"NOW: {now:%A %B %d %Y, %H:%M} Toronto\n\nOPEN PROMISES:")
print("\n".join(promises.report()) or "(none)")
log = promises.home() / "Brain/Octavian/log.md"
today = [l for l in log.read_text().splitlines() if l.startswith(f"- {now:%F}")] if log.exists() else []
print("\nYOUR LOG TODAY:\n" + ("\n".join(today) or "(nothing)"))
