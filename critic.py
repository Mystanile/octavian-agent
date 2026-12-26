"""Octavian's second opinion: asks a different company's model (Google Gemini) to attack a decision.

  critic.py < question.txt     neutral question plus the facts, in; the critic's case, out
  critic.py test               check that it works (uses one request)

One request per opinion. If the first model is busy or out of quota, it tries the next.
Every use is recorded in log.md (never the question), so a claimed second opinion can be checked.
The key is read from Hermes's own settings or the Mac keychain, and is never printed.
Google may use free-tier text to improve its products, so emails and phone numbers are removed.
"""
import json, os, re, subprocess, sys, time, urllib.error, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo
from promises import home

MODELS = ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"]  # best first; the last is weaker but rarely busy
URL = os.environ.get("CRITIC_TEST_URL", "https://generativelanguage.googleapis.com/v1beta/models")
WAITS = [8, 25]  # seconds between rounds when Google is busy
LIMIT = 150      # give up after this many seconds
LOG = home() / "Brain/Octavian/log.md"
ROLE = """You are a critic giving a second opinion on someone's decision. You have no stake in it and nobody's feelings to protect.
Work out your own answer from the facts given. Then reply in under 250 words, plain language, with exactly:
VERDICT: your answer in one sentence, and how sure you are.
AGAINST THE OBVIOUS CHOICE: the strongest honest case.
MISSING: what hasn't been considered, or which stated fact looks shaky.
WOULD CHANGE THE ANSWER: the one fact most worth finding out.
If the obvious choice is right, say so. Don't invent objections. Don't invent facts, and say when you're guessing."""


def key():
    for env in (home() / ".hermes/profiles/octavian/.env", home() / ".hermes/.env"):
        try:
            text = env.read_text()
        except OSError:
            continue
        for name in ("GOOGLE_API_KEY", "GEMINI_API_KEY"):
            found = re.findall(rf"(?m)^\s*(?:export\s+)?{name}\s*=\s*[\"']?([^\s\"'#]+)", text)
            if found:
                return found[-1]
    try:
        r = subprocess.run(["security", "find-generic-password", "-s", "octavian-gemini", "-w"],
                           capture_output=True, text=True, timeout=30)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def log(line):
    try:
        with LOG.open("a") as f:
            f.write(f"- {datetime.now(ZoneInfo('America/Toronto')):%Y-%m-%d %H:%M} {line}\n")
    except OSError:
        pass


def ask(model, k, question, timeout):
    body = {"systemInstruction": {"parts": [{"text": ROLE}]},
            "contents": [{"role": "user", "parts": [{"text": question}]}],
            "generationConfig": {"maxOutputTokens": 8192}}
    req = urllib.request.Request(f"{URL}/{model}:generateContent", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "x-goog-api-key": k})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.load(r)
    parts = (d.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
    if not text:
        raise ValueError("empty answer")
    return text


def main():
    test = sys.argv[1:] == ["test"]
    q = "Is it a good idea to buy a gym membership you'll use once a month?" if test else sys.stdin.read().strip()
    if not q:
        print("Send the question and the facts on standard input.")
        return 1
    q = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[email]", q)
    q = re.sub(r"(?<!\d)(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?!\d)", "[phone]", q)
    k = key()
    if not k:
        print("CRITIC UNAVAILABLE: no Gemini key found.")
        return 2
    why, start = [], time.monotonic()
    models = list(MODELS)
    for wait in [0] + WAITS:
        if not models or time.monotonic() - start + wait > LIMIT - 10:
            break
        time.sleep(wait)
        for m in list(models):
            left = LIMIT - (time.monotonic() - start)
            if left < 5:
                break
            try:
                text = ask(m, k, q, min(60, left))
                log(f"Critic answered ({m}){', test' if test else ''}.")
                print(f"Critic works ({m})." if test else f"SECOND OPINION ({m}):\n{text}")
                return 0
            except urllib.error.HTTPError as e:
                reason = {429: "out of free quota or too fast", 404: "model not available", 400: "key or request refused",
                          401: "key refused", 403: "key refused", 503: "Google is overloaded"}.get(e.code, "Google had a problem")
                why.append(f"{m}: {reason} ({e.code})")
                if e.code in (400, 401, 403, 404):
                    models.remove(m)
            except Exception as e:
                why.append(f"{m}: {type(e).__name__}")
    msg = "CRITIC UNAVAILABLE: " + "; ".join(dict.fromkeys(why))
    log(msg)
    print(msg)
    return 2


if __name__ == "__main__":
    sys.exit(main())
