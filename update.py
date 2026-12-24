"""Adds new NerdZero Shorts to index.html. Runs from .github/workflows/update.yml, or by hand: python3 update.py"""
import html, json, re, sys, urllib.request

CHANNEL = "UCZVnUHQ4Vs4cmk8WLX2I5Yg"
FEED = "https://www.youtube.com/feeds/videos.xml?channel_id=" + CHANNEL
PAGE = "index.html"

# Checked in this order; the first match wins. Anything else is O (Others).
RULES = [
    ('L', 'laptop|macbook|vivobook|zenbook|probook|elitebook|omnibook|thinkbook|ideapad|\\byoga (?!tab)|legion (?!go)|\\bLOQ\\b|victus|omen 16|omen max|gram book|googlebook|galaxy book|xps 13|zbook ultra|\\bV15 G7|\\bV16\\b|gaming a16|crosshair 16|stealth a16|swift x|nitro v 16|expertbook|proart p|tuf gaming [af]1|alienware 16|book 14 2027|mnt reform'),
    ('A', '\\b(claude|gemini(?! siri)|chatgpt|openai|anthropic|gpt|muse|genie|siri|robot|humanoid|robotaxis?|jensen|genspark|ai (?:gadget|device|ring|videos|news|agents|study|glasses|supercomputer|upgrades|premium|mini pc|wallet)|aina|supercomputer|dgx|stream ring|intelligence usage|top aero|halo glasses|specs ar|smart glasses|intelligent eyewear|ray-ban meta|voicepad)\\b'),
    ('S', 'iphone duo|iphone (?:air|1\\d)|galaxy (?:[saz]\\d|z |w27|s2)|pixel 1\\d|\\bphone\\b|smartphone|razr|signature 27|moto g|redmagic|hmd xr|android (?:18|features)|\\bios\\b|poco |titan 2|tank 5|librem|fairphone gen|callback 8020|enough phone|new android features'),
    ('G', 'gaming|fusion pro|nitro xv|keyboard|controller|mouse\\b|headset|\\bps5\\b|ps vr|playstation|dualsense|xbox|nintendo|switch 2|steam\\b|legion go|rog |razer|steelseries|hyperx|logitech g|corsair|turtle beach|8bitdo|gamesir|ayaneo|anbernic|mangmi|gpd win|retro|msi claw|predator atlas|gta 6|fortnite|minecraft|zelda|pikmin|elder scrolls|stellar blade|wolverine|layton|picross|attack on titan|soulslike|silksong|path of exile|witchfire|efootball|stage tour|astro bot|nba 2k|metal gear|marvel tokon|forza|glorious gmmk|ultragear|odyssey|alienware|viewsonic|250hz|240hz|600hz|360hz|1100hz|750hz|evercade|analogue|playdate|amiga|hori |raikiri|pimax|quest 3s|dpvr|flatout|ravenswatch|duskbloods|gravastar|m50xsts|backbone|easysmx|retroid|colorfire|game boy|ocarina|inzone|astro a50|atk rs6|tpax|infinakore|geforce|radeon|rx 9050|tcl 27c2|stream deck|eschaton|lobo|aether|horipad'),
]


def category(title):
    for key, words in RULES:
        if re.search(words, title, re.I):
            return key
    return "O"


def headline(t):
    t = re.sub(r"\s*#\w+", "", t).strip()
    if "$" in t:
        t = re.sub(r",? (?:or )?around (?:₹|Rs )[\d,]+", "", t)
    t = t.replace(" — ", ": ")
    t = re.sub(r"\b(?:US )?deal verdict$", "deal", t, flags=re.I)
    t = re.sub(r":? verdict$", ": the verdict", t, flags=re.I)
    return t[:1].upper() + t[1:]


def summary(d):
    line = d.strip().split("\n")[0].strip()
    if not line or line.lower().startswith(("follow", "#", "http", "music")):
        return ""
    if len(line) > 190:
        cut = line[:190]
        end = max(cut.rfind(". "), cut.rfind("; "))
        line = cut[: end + 1] if end > 60 else cut.rsplit(" ", 1)[0].rstrip(",:;") + "…"
    return line if line[-1] in ".!?…" else line + "."


def entries(xml):
    for e in xml.split("<entry>")[1:]:
        get = lambda tag: html.unescape((re.search(rf"<{tag}>(.*?)</{tag}>", e, re.S) or [0, ""])[1])
        yield get("yt:videoId"), get("title"), get("published"), get("media:description")


def update(page, xml):
    """Returns the new page and how many videos were added."""
    start = page.index("const SHORTS=[\n") + len("const SHORTS=[\n")
    end = page.index("\n];", start)
    known = set(re.findall(r'^\["([\w-]{11})"', page[start:end], re.M))
    feed = [e for e in entries(xml) if re.fullmatch(r"[\w-]{11}", e[0])]
    new = [e for e in sorted(feed, key=lambda e: e[2], reverse=True) if e[0] not in known]
    if not new:
        return page, 0
    rows = []
    for vid, title, _, desc in new:
        title = headline(title)
        row = json.dumps([vid, category(title), title, summary(desc)], ensure_ascii=False, separators=(",", ":"))
        rows.append(row.replace("</", "<\\/") + ",\n")
    page = page[:start] + "".join(rows) + page[start:]
    page = re.sub(r'const UPDATED="[^"]*"', f'const UPDATED="{new[0][2]}"', page, count=1)
    return page, len(new)


if __name__ == "__main__":
    req = urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0 (NerdZero site updater)"})
    xml = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    if "<entry>" not in xml:
        sys.exit("The YouTube feed came back empty, so nothing was changed.")
    page, n = update(open(PAGE, encoding="utf-8").read(), xml)
    if n:
        open(PAGE, "w", encoding="utf-8").write(page)
    print(f"{n} new videos")
