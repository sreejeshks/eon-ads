import csv, json, datetime as dt, re, sys, os
sys.path.insert(0, "/home/claude/reelhost/kit")
import poster as P

TODAY = dt.date(2026, 11, 30)
MON = {m: i for i, m in enumerate(["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"], 1)}
MONL = ["", "January","February","March","April","May","June","July","August","September","October","November","December"]
DONE = set("""uae-national-day-at-global-village national-day-drone-show-at-global-village andrea-bocelli-live-in-abu-dhabi
bolshoi-theatre-the-tsars-bride steve-harvey-at-al-majaz-amphitheatre hala-mohanlal-the-complete-lalettan-show formula-1-abu-dhabi-grand-prix
zara-larsson-and-lewis-capaldi-abu-dhabi-gp-concert bolshoi-ballet-the-nutcracker pluma-circus-show""".split())

def parse_dates(s):
    s = s.replace("–", "-").replace("—", "-")
    s = re.sub(r"^(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+", "", s.strip())
    if "-" in s:
        a, b = [x.strip() for x in s.split("-", 1)]
        bd, bm, by = b.split(); bd = int(bd); bm = MON[bm]; by = int(by)
        ap = a.split(); ad = int(ap[0]); am = MON[ap[1]] if len(ap) > 1 else bm
        ay = int(ap[2]) if len(ap) > 2 else (by if am <= bm else by - 1)
        return dt.date(ay, am, ad), dt.date(by, bm, bd)
    d, m, y = s.split(); x = dt.date(int(y), MON[m], int(d)); return x, x

def wd(d): return d.strftime("%a")
def fmt(start, end):
    if start <= TODAY:
        return "ON", "NOW", f"Now on · until {end.day} {MONL[end.month]}" + (f" {end.year}" if end.year != 2026 else "")
    yr = (lambda d: f" {d.year}" if d.year != 2026 else "")
    if start == end:
        return str(start.day), MONL[start.month][:3], f"{start.strftime('%A')} {start.day} {MONL[start.month]}{yr(start)}"
    if start.month == end.month:
        return f"{start.day}–{end.day}", MONL[start.month][:3], f"{wd(start)} {start.day} – {wd(end)} {end.day} {MONL[end.month]}{yr(end)}"
    return str(start.day), MONL[start.month][:3], f"{wd(start)} {start.day} {MONL[start.month][:3]} – {wd(end)} {end.day} {MONL[end.month][:3]}{yr(end)}"

BG = {"Concerts": [0, 4, 5, 9, 10], "Festivals": [2, 3, 6], "Comedy": [7, 0, 4], "Theatre": [0, 11, 9], "Family": [8, 6, 3],
      "Sports": [2, 3, 6], "Nightlife": [5, 10, 2], "Dining": [11, 5, 10], "Business": [6, 3], "Christmas": [8, 2, 3], "New Year": [2, 3, 6, 8]}
CATLABEL = {"Concerts": "Concert", "Festivals": "Festival", "Christmas": "Christmas", "New Year": "New Year's Eve"}
EMOJI = {"Concerts": "🎤", "Festivals": "🎉", "Comedy": "😂", "Theatre": "🎭", "Family": "👨‍👩‍👧", "Sports": "🏟️", "Nightlife": "🪩",
         "Dining": "🍽️", "Business": "💼", "Christmas": "🎄", "New Year": "🎆"}
LINE = {"Concerts": "Live music you don't want to miss.", "Festivals": "A festival day out worth planning for.",
        "Comedy": "A night of big laughs.", "Theatre": "A night at the theatre.", "Family": "A great day out for the whole family.",
        "Sports": "Catch the action live.", "Nightlife": "Your next big night out.", "Dining": "A dining experience worth booking.",
        "Business": "Learn, network and get inspired.", "Christmas": "Celebrate Christmas in style.", "New Year": "Ring in 2027 in style."}
def tagify(s): return "#" + re.sub(r"[^A-Za-z0-9]", "", s.title())

rows = [r for r in csv.DictReader(open("/home/claude/posters/all_events.csv")) if r["slug"] not in DONE]
evs = []
cnt = {}
for r in rows:
    s, e = parse_dates(r["dates"])
    if e < TODAY: continue
    cat = r["category"]
    k = cnt.get(cat, 0); cnt[cat] = k + 1
    bgi = BG.get(cat, [2])[k % len(BG.get(cat, [2]))]
    day, mon, line = fmt(s, e)
    venue = r["venue"].strip() or r["city"]
    # deadline: upcoming -> 1 day before start ; running -> end minus 10 days (long deals go later)
    if s > TODAY: key = s - dt.timedelta(days=1)
    else: key = max(TODAY, e - dt.timedelta(days=10))
    price = r["price"].strip().replace(";", ",")
    evs.append(dict(slug=r["slug"], title=r["title"], cat=CATLABEL.get(cat, cat), rawcat=cat, date_day=day, date_mon=mon, date_line=line,
                    venue=venue, city=r["city"], country=r["country"], price=price, bg=f"bg/bg{bgi}.jpg", start=s.isoformat(),
                    end=e.isoformat(), key=key.isoformat(), deadline=(s if s > TODAY else e).isoformat()))
evs.sort(key=lambda x: (x["key"], x["start"]))

# slots: today (after 11:15, max 16 more), then 25/day 10:10-23:30
def day_slots(d, n, start_h=10, start_m=10, end_h=23, end_m=30):
    t0 = dt.datetime.combine(d, dt.time(start_h, start_m)); t1 = dt.datetime.combine(d, dt.time(end_h, end_m))
    step = (t1 - t0) / max(1, n - 1)
    return [(t0 + step * i) for i in range(n)]
taken = {dt.datetime(2026,11,30,h,m) for h,m in [(10,30),(11,0),(12,0),(12,45),(13,30),(14,30),(15,30),(16,30),(17,30),(18,30),(19,30),(20,30),(21,30),(22,30)]}
taken |= {dt.datetime(2026,12,1,h,m) for h,m in [(11,30),(13,30),(16,30),(19,30),(21,0),(22,30)]}
slots = []
for t in day_slots(TODAY, 16, 11, 15, 23, 45):
    slots.append(t)
d = TODAY + dt.timedelta(days=1)
while len(slots) < len(evs):
    for t in day_slots(d, 25): slots.append(t)
    d += dt.timedelta(days=1)
def nudge(t):
    t = t.replace(second=0, microsecond=0); t = t.replace(minute=(t.minute // 5) * 5)
    while any(abs((t - x).total_seconds()) < 600 for x in taken): t += dt.timedelta(minutes=10)
    taken.add(t); return t
late = []
for ev, t in zip(evs, slots):
    t = nudge(t); ev["post_at"] = t.strftime("%Y-%m-%dT%H:%M:00")
    if t.date() > dt.date.fromisoformat(ev["deadline"]): late.append(ev["slug"])

os.makedirs("/home/claude/reelhost/posters/all", exist_ok=True)
for i, ev in enumerate(evs, 1):
    fn = f"{i:03d}_{ev['slug'][:60]}.jpg"
    P.poster(ev, os.path.join("/home/claude/reelhost/kit", ev["bg"])).save(f"/home/claude/reelhost/posters/all/{fn}", quality=90)
    ev["file"] = fn
    em = EMOJI.get(ev["rawcat"], "🎟️")
    where = ev["venue"] + (", " + ev["city"] if ev["city"] and ev["city"] not in ev["venue"] else "")
    cap = f"{em} {ev['title']}\n📅 {ev['date_line']}\n📍 {where}\n"
    if ev["price"]: cap += f"💰 {ev['price']}\n"
    cap += f"\n{LINE.get(ev['rawcat'], '')} 🎟️ Book now at majlislive.online\n\n📩 booknow@majlislive.online\n"
    tags = ["#MajlisLive", tagify(ev["city"] + " Events") if ev["city"] else "#GCCEvents", tagify(ev["cat"].replace("'", "")),
            tagify((ev["country"] or "UAE") + " Events"), "#ThingsToDo"]
    ev["caption"] = cap + " ".join(dict.fromkeys(tags))
json.dump(evs, open("/home/claude/posters/schedule_all.json", "w"), ensure_ascii=False, indent=1)
print("events:", len(evs), "late:", late)
from collections import Counter
print(sorted(Counter(e["post_at"][:10] for e in evs).items()))
