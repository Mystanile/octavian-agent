"""Myst's promise list, kept as a plain checklist in ~/Brain/Octavian/promises.md.

  promises.py list
  promises.py add "what he said he'd do" YYYY-MM-DD
  promises.py done N
  promises.py slip N YYYY-MM-DD     he missed it, new date
  promises.py move N YYYY-MM-DD     the plan changed, not a miss
  promises.py drop N                he decided not to do it
"""
import os, pwd, re, sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

def home():
    """The real home folder, even if Hermes gives scripts a different HOME."""
    return Path(os.environ.get("OCTAVIAN_TEST_HOME") or pwd.getpwuid(os.getuid()).pw_dir)


FILE = home() / "Brain/Octavian/promises.md"
HEAD = "# Promises\nThings Myst said he'd do. Octavian keeps this, but you can edit it by hand.\n\n"
ROW = re.compile(r"^- \[(.)\] #(\d+) \| (\d{4}-\d\d-\d\d) \| (.*?) \| said (\d{4}-\d\d-\d\d) \| slipped (\d+)\s*$")


def today():
    return datetime.now(ZoneInfo("America/Toronto")).date()


def read():
    lines = FILE.read_text().splitlines() if FILE.exists() else HEAD.splitlines()
    return lines, {int(m[2]): (i, m) for i, l in enumerate(lines) if (m := ROW.match(l))}


def write(lines):
    FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = FILE.with_name(".promises.tmp")
    tmp.write_text("\n".join(lines).rstrip("\n") + "\n")
    os.replace(tmp, FILE)


def row(mark, n, due, text, said, slips):
    return f"- [{mark}] #{n} | {due} | {text} | said {said} | slipped {slips}"


def report():
    lines, rows = read()
    out, t = [], today()
    for n, (_, m) in sorted(rows.items(), key=lambda kv: kv[1][1][3]):
        if m[1] != " ":
            continue
        d = (date.fromisoformat(m[3]) - t).days
        when = "DUE TODAY" if d == 0 else "due tomorrow" if d == 1 else f"due in {d} days" if d > 0 else f"OVERDUE by {-d} day{'s' if d < -1 else ''}"
        slips = int(m[6])
        note = f", slipped {slips}x" if slips else ""
        note += " -> ASK IF HE STILL WANTS IT" if slips >= 3 else ""
        out.append(f"#{n} {m[4]} ({when}, {m[3]}; said it {m[5]}{note})")
    return out


def main(a):
    if not a or a[0] == "list":
        print("\n".join(report()) or "No open promises.")
        return 0
    lines, rows = read()
    cmd = a[0]
    if cmd == "add" and len(a) == 3:
        due = date.fromisoformat(a[2])
        if due < today():
            print(f"{due} is in the past. Today is {today()}.")
            return 1
        text = re.sub(r"\s+", " ", a[1].replace("|", "/")).strip()
        for n, (_, m) in rows.items():
            if m[1] == " " and m[4].lower() == text.lower():
                print(f"Already on the list as #{n}, due {m[3]}.")
                return 0
        n = max(rows, default=0) + 1
        lines.append(row(" ", n, due, text, today(), 0))
        write(lines)
        print(f"Added #{n}: {text}, due {due:%A %b %d}.")
        return 0
    if cmd in ("done", "drop", "slip", "move") and len(a) >= 2:
        n = int(a[1].lstrip("#"))
        if n not in rows:
            print(f"There's no promise #{n}.")
            return 1
        i, m = rows[n]
        mark, due, slips = m[1], m[3], int(m[6])
        if cmd in ("done", "drop"):
            mark = "x" if cmd == "done" else "-"
        elif len(a) == 3:
            due, mark = date.fromisoformat(a[2]), " "
            slips += cmd == "slip"
        else:
            print("Give a new date, like 2026-12-24.")
            return 1
        lines[i] = row(mark, n, due, m[4], m[5], slips)
        write(lines)
        print({"done": "Done", "drop": "Dropped", "slip": f"Slipped {slips}x, now {due}", "move": f"Moved to {due}"}[cmd] + f": {m[4]}")
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except ValueError as e:
        print(f"That didn't work: {e}")
        sys.exit(1)
