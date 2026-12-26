"""Finds new internships in public lists on GitHub, leaves out what cannot fit or was looked at before, and lets the AI score the rest. The good ones go to the application worker (apply.py). Nothing is sent from here."""
import csv, html, json, re, time, urllib.error, urllib.request
from datetime import datetime
from urllib.parse import urlsplit

import suite

RAW = 'https://raw.githubusercontent.com/'
LISTS = [('Simplify', RAW + 'SimplifyJobs/Summer2027-Internships/dev/.github/scripts/listings.json'), ('vanshb03', RAW + 'vanshb03/Summer2027-Internships/dev/.github/scripts/listings.json'),
         ('Canadian Tech Internships', RAW + 'negarprh/Canadian-Tech-Internships-2027/main/README.md'), ('speedyapply international', RAW + 'speedyapply/2027-SWE-College-Jobs/main/INTERN_INTL.md'), ('speedyapply AI', RAW + 'speedyapply/2027-AI-College-Jobs/main/INTERN_INTL.md')]
INTERN = re.compile(r'\b(intern(ship)?s?|co-?op|student|stage|stagiaire|trainee|placement|undergrad\w*)\b', re.I)
OURS = re.compile(r'software|develop|engineer|program|data|machine learning|\bml\b|\bai\b|artificial|robot|embedded|firmware|hardware|electr|cloud|devops|security|cyber|analy|automation|quant|comput|network|full.?stack|front.?end|back.?end|mobile|\bios\b|android|web|technology|\bit\b|product|fpga|asic|silicon|test|\bqa\b', re.I)
NOT = re.compile(r"ph\.?\s?d|doctoral|master'?s|\bmba\b|\bmsc?\b|graduate (student|intern)|senior|\bstaff\b|new.?grad|full.?time|winter|spring|fall|autumn|2026|2028|\bnurs|clinical|unpaid", re.I)
GULF = re.compile(r'\b(saudi|riyadh|jeddah|dhahran|khobar|neom|thuwal|emirates|uae|dubai|abu dhabi|qatar|doha|kuwait|bahrain|manama|oman|muscat)\b', re.I)
MOST, ROOM, EACH = 120, 25, 2      # jobs scored in one round, how many found ones may wait to be done, and how many of one company


def plain(text): return ' '.join(re.findall(r'\w+', html.unescape(str(text)).lower()))
def same(company, role): return plain(company) + '|' + ' '.join(w for w in plain(role).split() if not re.fullmatch(r'20\d\d|summer|intern|internship|co|op|coop|student|may|august|4|months?', w))
def alike(company, role, taken):
    """The same job under a slightly other name: most words of the shorter name are in the longer one. A new job lost is better than two applications for one."""
    words = lambda r: {w[:6] for w in same('', r)[1:].split()} - {'and', 'of', 'the', 'for', 'in', 'de'}
    a = words(role)
    return any(a and b and len(a & b) >= .75 * min(len(a), len(b)) for b in map(words, taken.get(firm(company), [])))


def firm(name): return ''.join((plain(name).split() or [''])[:1])


def by_firm(jobs):
    out = {}
    for j in jobs: out.setdefault(firm(j.get('company', '')), []).append(j.get('role', ''))
    return out


def spot(link): u = urlsplit(link); return (u.netloc.removeprefix('www.') + re.sub(r'/(apply|login)?/?$', '', u.path)).lower() + ('?' + u.query if re.search(r'(job|req|gh_j|p)?id=|gh_jid', u.query, re.I) else '')


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'job-list-reader'}), timeout=60) as r: return r.read(40_000_000).decode(errors='replace')


def read(name, text):
    """Every live posting of one list as {company, role, place, link, sponsor, at, source}."""
    if text.lstrip().startswith('['):
        for x in json.loads(text):
            if not x.get('active') or not x.get('is_visible', True) or not str(x.get('url', '')).startswith('https://'): continue
            terms = ' '.join(x.get('terms') or [x.get('season') or ''])
            if 'Summer 2027' not in terms and terms != 'Summer': continue
            if x.get('degrees') and not re.search("bachelor|associate", ' '.join(x['degrees']), re.I): continue
            yield {'company': str(x['company_name'])[:120], 'role': str(x['title'])[:200], 'place': '; '.join(x.get('locations') or [])[:160], 'link': x['url'], 'sponsor': x.get('sponsorship') or '', 'at': x.get('date_posted') or 0, 'source': name}
        return
    company = ''
    for line in text.split('\n'):
        cells = [c.strip() for c in line.strip().strip('|').split('|')] if line.startswith('|') else []
        clean = lambda c: html.unescape(re.sub(r'<[^>]+>|\[!\[.*?\]\(.*?\)\]|\*\*|\[([^\]]*)\]\([^)]*\)', r'\1', c)).strip()
        if cells and clean(cells[0]) not in ('↳', ''): company = clean(cells[0])      # before a closed job is skipped: the rows under it are of the same company
        links = re.findall(r'https://[^\s)"\'<>\]]+', ' '.join(cells[3:])) if len(cells) > 4 else []
        link = next((l for l in links if not re.search(r'shields\.io|imgur|simplify\.jobs/p/', l)), '')
        if not link: continue
        try: at = datetime.strptime(cells[-1], '%b %d, %Y').timestamp()
        except ValueError: at = time.time() - 86400 * int((re.match(r'(\d+)d', cells[-1]) or [0, 30])[1])
        yield {'company': company[:120], 'role': clean(cells[1])[:200], 'place': clean(cells[2])[:160], 'link': link, 'sponsor': '', 'at': at, 'source': name}


def fits(one, country):
    """Out before the AI sees it: no internship, not our kind, another season, or no way to work there."""
    if not INTERN.search(one['role']) or not OURS.search(one['role']) or NOT.search(f"{one['company']} {one['role']}") or suite.NEVER.search(one['company']): return False
    return country == 'Canada' or one['sponsor'] not in ('U.S. Citizenship is Required', 'Does Not Offer Sponsorship')


def first(one, country):
    """What to look at first: Canada and the Gulf, then remote, then the rest, new ones before old ones."""
    return (0 if country == 'Canada' or GULF.search(one['place']) else 1 if re.search('remote', one['place'], re.I) else 2, -one['at'])


def new_ones(known_rows, jobs, seen, where, get=fetch):
    """All that nobody looked at yet, best first. known_rows: the whole tracker. where: place to country."""
    names = {same(r.get('company', ''), r.get('role', '')) for r in known_rows} | {same(j.get('company', ''), j.get('role', '')) for j in jobs.values()} | set(seen)
    spots = {spot(r.get('link') or '') for r in known_rows} | {spot(j.get('link') or '') for j in jobs.values()}
    out, wrong, taken = {}, [], by_firm([*known_rows, *jobs.values()])
    for name, url in LISTS:
        try: found = list(read(name, get(url)))
        except Exception as e: wrong.append(f'{name}: {type(e).__name__}'); continue
        for one in found:
            k = same(one['company'], one['role'])
            if k in names or k in out or spot(one['link']) in spots or not fits(one, where(one['place'])) or alike(one['company'], one['role'], taken): continue
            out[k] = one
    return sorted(out.items(), key=lambda x: first(x[1], where(x[1]['place']))), wrong


def rows():
    with open(suite.STORE / 'tracker.csv', newline='') as f: return [{(k or '').strip().lower(): (v or '') if isinstance(v, str) else '' for k, v in r.items()} for r in csv.DictReader(f)]


def real(link):
    """Where a short link leads, so that a job is not taken twice under two addresses. A site that will not say keeps the short one."""
    if not re.search(r'go\.vansh|zapply|simplify\.jobs|bit\.ly', link): return link
    try:
        with urllib.request.urlopen(urllib.request.Request(link, headers={'User-Agent': 'job-list-reader'}), timeout=15) as r: return r.geturl()
    except urllib.error.HTTPError as e: return e.geturl() or link
    except Exception: return link


def pick(found, jobs):
    """The next ones to score: not three of one company, and not more than one round."""
    count, out, taken = {}, [], {}
    for j in jobs.values():
        if j.get('found') and j.get('state') != 'dropped': count[plain(j['company'])] = count.get(plain(j['company']), 0) + 1
    for k, one in found:
        c = plain(one['company'])
        if count.get(c, 0) >= EACH or alike(one['company'], one['role'], taken): continue
        taken.setdefault(firm(one['company']), []).append(one['role']); count[c] = count.get(c, 0) + 1; out.append((k, one))
        if len(out) == MOST: break
    return out
