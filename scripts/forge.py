#!/usr/bin/env python3
"""
forge.py — Technomancer profile forge for github.com/Affend

Generates every image used in README.md as self-contained animated SVGs
(fonts embedded, no third-party image services), so the whole profile
shares one palette and never shows a broken image.

  python scripts/forge.py              # live data (needs GH_TOKEN or GITHUB_TOKEN)
  python scripts/forge.py --offline    # sample data, for local previews

Only the Python standard library is used.
"""
import base64, datetime as dt, json, math, os, random, sys, urllib.request
from pathlib import Path

USER = "Affend"
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
OUT = ASSETS / "forged"
OFFLINE = "--offline" in sys.argv

# ─────────────────────────── palette ───────────────────────────
VOID   = "#000000"
ABYSS  = "#0d0000"
DUSK   = "#1a0505"
IRON   = "#2b1010"   # dark "armor" tone for circuitry / tech lines
CRIMSON= "#8b0000"
BLOOD  = "#b30000"
GLOW   = "#ff1a1a"
EMBER  = "#ff4d4d"
BONE   = "#f0e6e6"   # primary text
ASH    = "#a88a8a"   # secondary text
LEVELS = ["#1a0808", "#4a0000", "#7a0000", "#b30000", "#ff1a1a"]

# ─────────────────────────── content ───────────────────────────
# Project cards are synced with your public repositories: the most recently pushed
# repos (forks and EXCLUDE_REPOS skipped) become clickable cards in README.md.
# OVERRIDES only polish how a repo is shown; any new repo appears automatically.
MAX_PROJECTS = 8
EXCLUDE_REPOS = {"Affend", "Documents"}
OVERRIDES = {
    "gym-assistant": dict(title="Gym Assistant", tag="AI · WEB",
        desc="Gym app with a local AI Buddy (qwen2.5:7b via Ollama) and a leveling system. All AI runs on-device, zero API cost."),
    "SolveFirst": dict(title="SolveFirst", tag="AI · WEB",
        desc="Turns lecture slides into problem-first worked examples, every step linked to its slide. STACK 2026 Top 10 finalist."),
    "LaptopPrice-PredictionLaptopPrice": dict(title="LaptopPrice", tag="ML · WEB",
        desc="Laptop price prediction with machine-learning regression, served through a Next.js website."),
    "Conventional-Vending-Machine-System-for-Blind-Box": dict(title="Blind Box Vending Machine", tag="DIGITAL DESIGN",
        desc="FSM-based vending machine for blind boxes, written in SystemVerilog."),
    "Smart-Lock-ESP32": dict(title="Smart Lock ESP32", tag="IOT", desc="ESP32-based smart lock system."),
    "sea11-coding-practice": dict(title="SEA11 Coding Practice", tag="WEB · LAB",
        desc="Coding practice site for SEA Lab Gen 11, built with Next.js."),
    "SG-GameDev-2026": dict(title="SG GameDev 2026", tag="GAME DEV",
        desc="Game Development Study Group 2026 at SEA Lab."),
    "SEA-Chan-Adventure": dict(title="SEA-Chan Adventure", tag="GAME DEV",
        desc="Futuristic survivor-like showcase game for SEA Gen 11: survive robot waves, level up, beat the bosses."),
    "Showcase-GameDev-SEA11": dict(title="GameDev Showcase SEA11", tag="GAME DEV", desc="Game Dev showcase for SEA Lab Gen 11."),
    "BookBound-Showcase": dict(title="BookBound", tag="GAME DEV", desc="BookBound game showcase."),
    "kasrw-website": dict(title="Kas Digital RW 25", tag="CLOUD",
        desc="Neighborhood finance app. FastAPI backend, 3-tier AWS deployment automated with Ansible + Nginx."),
    "Affend.github.io": dict(title="Portfolio", tag="WEB", desc="Personal portfolio site."),
}

SKILLS = [
    ("TONGUES", [("c","C"),("cplusplus","C++"),("python","Python"),("javascript","JavaScript"),
                 ("typescript","TypeScript"),("@chip","Verilog"),("php","PHP"),("html5","HTML"),
                 ("css","CSS"),("@db","SQL")]),
    ("SILICON RITES", [("stmicroelectronics","STM32"),("arduino","Arduino"),("espressif","ESP32"),
                       ("platformio","PlatformIO"),("@chip","FPGA/SKY130"),("kicad","KiCad"),
                       ("easyeda","EasyEDA"),("@chip","Wokwi"),("tinkercad","Tinkercad")]),
    ("WEB · DATA · AI", [("nextdotjs","Next.js"),("react","React"),("fastapi","FastAPI"),
                         ("postgresql","PostgreSQL"),("mysql","MySQL"),("tidb","TiDB"),
                         ("minio","MinIO"),("scikitlearn","scikit-learn"),("googlegemini","Gemini")]),
    ("CLOUD INCANTATIONS", [("@cloud","AWS EC2"),("ansible","Ansible"),("docker","Docker"),
                            ("nginx","Nginx"),("linux","Linux"),("vercel","Vercel"),
                            ("supabase","Supabase"),("git","Git"),("githubactions","Actions"),
                            ("claude","Claude Code")]),
]

INCANTATIONS = [
    "Computer Engineering @ Telkom University",
    "Lab Assistant - SEA Laboratory, Research Division",
    "Summoning firmware from bare silicon",
    "Binding AI, cloud and embedded into one spell",
]

# ─────────────────────────── helpers ───────────────────────────
def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))

_font_cache = {}
def font_css(*names):
    fam = {"cinzel-700": ("Cz", 700), "cinzel-900": ("Cz", 900),
           "jbm-400": ("Jb", 400), "jbm-700": ("Jb", 700)}
    out = []
    for n in names:
        if n not in _font_cache:
            _font_cache[n] = base64.b64encode((ASSETS / "fonts" / f"{n}.woff2").read_bytes()).decode()
        f, w = fam[n]
        out.append(f"@font-face{{font-family:'{f}';font-weight:{w};font-display:swap;"
                   f"src:url(data:font/woff2;base64,{_font_cache[n]}) format('woff2')}}")
    return "".join(out)

BASE_CSS = """
.cz{font-family:'Cz',Georgia,serif}.jb{font-family:'Jb',Consolas,monospace}
.spin{transform-box:fill-box;transform-origin:center;animation:spin 90s linear infinite}
.spinr{transform-box:fill-box;transform-origin:center;animation:spin 60s linear infinite reverse}
.spinf{transform-box:fill-box;transform-origin:center;animation:spin 36s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.breathe{animation:breathe 5s ease-in-out infinite}
@keyframes breathe{0%,100%{opacity:.55}50%{opacity:1}}
.pulse{stroke-dasharray:8 92;animation:pulse 6s cubic-bezier(.45,0,.55,1) infinite}
@keyframes pulse{0%{stroke-dashoffset:100;opacity:0}12%{opacity:1}88%{opacity:1}100%{stroke-dashoffset:-8;opacity:0}}
.orbit{stroke-dasharray:6 94;animation:orbit 9s linear infinite}
@keyframes orbit{to{stroke-dashoffset:-100}}
.rise{}
@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
.grow{transform-box:fill-box;transform-origin:left center;
      }
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""

def svg(w, h, body, fonts=("cinzel-700", "jbm-400"), css="", label="", defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{esc(label)}"><title>{esc(label)}</title>'
            f'<style>{font_css(*fonts)}{BASE_CSS}{css}</style>'
            f'<defs>{common_defs()}{defs}</defs>{body}</svg>')

def common_defs():
    return f"""
<linearGradient id="panel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ABYSS}"/><stop offset="1" stop-color="{VOID}"/></linearGradient>
<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BLOOD}"/><stop offset=".5" stop-color="{CRIMSON}" stop-opacity=".45"/><stop offset="1" stop-color="{BLOOD}"/></linearGradient>
<linearGradient id="fire" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{EMBER}"/><stop offset="1" stop-color="{BLOOD}"/></linearGradient>
<linearGradient id="barg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CRIMSON}"/><stop offset="1" stop-color="{GLOW}"/></linearGradient>
<pattern id="hex" width="28" height="48.5" patternUnits="userSpaceOnUse" patternTransform="scale(.8)">
  <path d="M14 0 L28 8.08 L28 24.25 L14 32.33 L0 24.25 L0 8.08 Z M14 32.33 L14 48.5" fill="none" stroke="{IRON}" stroke-width="1"/></pattern>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4" result="b"/>
  <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2"/></filter>
"""

def frame(w, h, title=None, hexgrid=True, pulse_delay=0.0):
    """Shared panel chrome: gradient body, hex armor, crimson edge, tech corner brackets,
    and a light pulse travelling around the border."""
    r = 14
    p = [f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="url(#panel)"/>']
    if hexgrid:
        p.append(f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="url(#hex)" opacity=".35"/>')
    p.append(f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="none" stroke="url(#edge)" stroke-width="1.4"/>')
    p.append(f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="none" stroke="{GLOW}" '
             f'stroke-width="2" pathLength="100" class="orbit" filter="url(#soft)" '
             f'style="animation-delay:-{pulse_delay:.2f}s;animation-duration:14s"/>')
    L = 18
    for (x, y, sx, sy) in [(8, 8, 1, 1), (w-8, 8, -1, 1), (8, h-8, 1, -1), (w-8, h-8, -1, -1)]:
        p.append(f'<path d="M{x} {y+sy*L} V{y} H{x+sx*L}" fill="none" stroke="{GLOW}" stroke-width="2" '
                 f'stroke-linecap="square" opacity=".85"/>')
        p.append(f'<circle cx="{x+sx*L+sx*5}" cy="{y}" r="1.6" fill="{GLOW}" class="breathe"/>')
    if title:
        p.append(f'<g transform="translate(28 40)">{mini_sigil(0, -6, 9)}'
                 f'<text x="20" y="0" class="cz" font-weight="700" font-size="17" letter-spacing="3.5" '
                 f'fill="{BONE}">{esc(title)}</text>'
                 f'<line x1="20" y1="10" x2="{w-56}" y2="10" stroke="{CRIMSON}" stroke-width="1" opacity=".7"/>'
                 f'<circle cx="{w-56}" cy="10" r="2.2" fill="{GLOW}" class="breathe"/></g>')
    return "".join(p)

def mini_sigil(cx, cy, r):
    tri = lambda a: " ".join(f"{cx + r*math.cos(math.radians(a+120*k)):.1f},{cy + r*math.sin(math.radians(a+120*k)):.1f}" for k in range(3))
    return (f'<g class="spinf"><circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{GLOW}" stroke-width="1.2"/>'
            f'<polygon points="{tri(-90)}" fill="none" stroke="{EMBER}" stroke-width="1"/>'
            f'<polygon points="{tri(90)}" fill="none" stroke="{BLOOD}" stroke-width="1"/></g>')

def rune(rng, s=1.0):
    """An original rune glyph built from a stem plus a few branch strokes."""
    h, w = 14*s, 8*s
    d = [f"M0 {-h/2:.1f} V{h/2:.1f}"]
    for _ in range(rng.randint(1, 3)):
        y0 = rng.uniform(-h/2, h/2*0.6)
        kind = rng.random()
        if kind < .35:   d.append(f"M0 {y0:.1f} L{w:.1f} {y0+w*.8:.1f}")
        elif kind < .7:  d.append(f"M0 {y0:.1f} L{-w:.1f} {y0+w*.8:.1f}")
        elif kind < .85: d.append(f"M{-w*.7:.1f} {y0:.1f} L{w*.7:.1f} {y0:.1f}")
        else:            d.append(f"M0 {y0:.1f} L{w*.7:.1f} {y0-w*.5:.1f} L{w*.7:.1f} {y0+w*.5:.1f} Z")
    return " ".join(d)

def sigil(cx, cy, R, seed=7, opacity=1.0):
    """The technomancer seal: rune ring (magic) wrapped around a circuit hexagon (technology)."""
    rng = random.Random(seed)
    g = [f'<g opacity="{opacity}">']
    # outer double ring + runes
    g.append(f'<g class="spin"><circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{BLOOD}" stroke-width="1.4"/>'
             f'<circle cx="{cx}" cy="{cy}" r="{R-22}" fill="none" stroke="{CRIMSON}" stroke-width="1"/>')
    n = 24
    for k in range(n):
        a = 360*k/n
        x, y = cx + (R-11)*math.cos(math.radians(a)), cy + (R-11)*math.sin(math.radians(a))
        g.append(f'<path d="{rune(rng, .75)}" transform="translate({x:.1f} {y:.1f}) rotate({a+90:.1f})" '
                 f'fill="none" stroke="{EMBER}" stroke-width="1.3" stroke-linecap="round" opacity=".85"/>')
    g.append('</g>')
    # tick ring (tech dial)
    g.append(f'<g class="spinr">')
    for k in range(72):
        a = math.radians(5*k); r1 = R-30; r2 = r1 - (9 if k % 6 == 0 else 4)
        g.append(f'<line x1="{cx+r1*math.cos(a):.1f}" y1="{cy+r1*math.sin(a):.1f}" x2="{cx+r2*math.cos(a):.1f}" '
                 f'y2="{cy+r2*math.sin(a):.1f}" stroke="{BLOOD if k%6 else GLOW}" stroke-width="1.2"/>')
    g.append('</g>')
    # hexagram + circuit hexagon
    rh = R - 46
    hexpts = [(cx + rh*math.cos(math.radians(60*k-90)), cy + rh*math.sin(math.radians(60*k-90))) for k in range(6)]
    g.append(f'<g class="spinf">')
    g.append(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in hexpts)}" fill="none" stroke="{CRIMSON}" stroke-width="1.3"/>')
    for t in (0, 1):
        pts = hexpts[t::2]
        g.append(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in pts)}" fill="none" '
                 f'stroke="{GLOW if t else EMBER}" stroke-width="1.1" opacity=".9"/>')
    for (x, y) in hexpts:
        g.append(f'<rect x="{x-3.5:.1f}" y="{y-3.5:.1f}" width="7" height="7" fill="{VOID}" stroke="{GLOW}" stroke-width="1.2" '
                 f'transform="rotate(45 {x:.1f} {y:.1f})"/>')
    g.append('</g>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{rh*0.42:.1f}" fill="none" stroke="{BLOOD}" stroke-width="1" '
             f'stroke-dasharray="3 5" class="spinr"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="5" fill="{GLOW}" filter="url(#glow)" class="breathe"/>')
    g.append('</g>')
    return "".join(g)

def embers(rng, n, x0, x1, ybase, rise=(90, 190)):
    out = []
    for _ in range(n):
        x = rng.uniform(x0, x1); r = rng.uniform(.8, 2.2); d = rng.uniform(6, 11)
        dy = rng.uniform(*rise); dx = rng.uniform(-18, 18)
        name = f"e{rng.randint(0, 10**8)}"
        out.append(f'<style>@keyframes {name}{{0%{{transform:translate(0,0);opacity:0}}15%{{opacity:.9}}'
                   f'100%{{transform:translate({dx:.0f}px,-{dy:.0f}px);opacity:0}}}}</style>'
                   f'<circle cx="{x:.1f}" cy="{ybase + rng.uniform(-10, 10):.1f}" r="{r:.1f}" fill="{rng.choice([GLOW, EMBER, BLOOD])}" '
                   f'style="animation:{name} {d:.1f}s ease-out infinite;animation-delay:-{rng.uniform(0, d):.1f}s"/>')
    return "".join(out)

def trace(points, delay, dur=6.0, width=1.3):
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in points)
    end = points[-1]
    return (f'<path d="{d}" fill="none" stroke="{IRON}" stroke-width="{width+0.6}" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="none" stroke="{CRIMSON}" stroke-width="{width*.6}" opacity=".6" stroke-linejoin="round"/>'
            f'<path d="{d}" pathLength="100" fill="none" stroke="{GLOW}" stroke-width="{width+0.8}" stroke-linecap="round" '
            f'class="pulse" filter="url(#soft)" style="animation-delay:-{delay:.2f}s;animation-duration:{dur:.1f}s"/>'
            f'<path d="{d}" pathLength="100" fill="none" stroke="{EMBER}" stroke-width="{width}" stroke-linecap="round" '
            f'class="pulse" style="animation-delay:-{delay:.2f}s;animation-duration:{dur:.1f}s"/>'
            f'<circle cx="{end[0]:.1f}" cy="{end[1]:.1f}" r="2.6" fill="{VOID}" stroke="{GLOW}" stroke-width="1.2"/>')

ICONS = json.loads((ASSETS / "icons.json").read_text())
GLYPHS = {  # original glyphs (24x24) for things without a brand icon
    "@chip": "M7 7h10v10H7z M9 2v5 M12 2v5 M15 2v5 M9 17v5 M12 17v5 M15 17v5 M2 9h5 M2 12h5 M2 15h5 M17 9h5 M17 12h5 M17 15h5",
    "@cloud": "M6.5 19h11a4.5 4.5 0 0 0 .6-8.96A6 6 0 0 0 6.6 9.2 5 5 0 0 0 6.5 19z",
    "@db": "M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3z M4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6 M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3",
}

def icon(slug, x, y, size, color):
    s = size / 24
    if slug.startswith("@"):
        return (f'<path d="{GLYPHS[slug]}" transform="translate({x} {y}) scale({s:.3f})" fill="none" '
                f'stroke="{color}" stroke-width="{1.8:.1f}" stroke-linejoin="round" stroke-linecap="round"/>')
    return f'<path d="{ICONS[slug]["path"]}" transform="translate({x} {y}) scale({s:.3f})" fill="{color}"/>'

def wrap(text, n):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + (1 if cur else 0) > n:
            lines.append(cur); cur = w
        else:
            cur = f"{cur} {w}" if cur else w
    if cur: lines.append(cur)
    return lines

def fmt(n):
    return f"{n/1000:.1f}k" if n >= 10000 else f"{n:,}"

# ─────────────────────────── data ───────────────────────────
def gql(query, variables=None):
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GH_TOKEN / GITHUB_TOKEN is not set (use --offline for a preview).")
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables or {}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "affend-profile-forge"})
    with urllib.request.urlopen(req, timeout=60) as r:
        res = json.load(r)
    if "errors" in res:
        sys.exit(f"GraphQL error: {res['errors']}")
    return res["data"]

MAIN_Q = """query($login:String!){user(login:$login){createdAt
 followers{totalCount}
 pullRequests{totalCount} issues{totalCount}
 repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST,ISSUE,REPOSITORY]){totalCount}
 repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100,orderBy:{field:PUSHED_AT,direction:DESC}){totalCount nodes{
   name description homepageUrl url stargazerCount pushedAt primaryLanguage{name}
   readme:object(expression:"HEAD:README.md"){... on Blob{text}}
   languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}
 contributionsCollection{totalCommitContributions restrictedContributionsCount
   totalPullRequestContributions totalIssueContributions
   contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""

YEAR_Q = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
 contributionsCollection(from:$from,to:$to){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""

def readme_blurb(text, n=150):
    """First prose paragraph of a README, stripped of markdown, for repos without a description."""
    import re
    if not text: return ""
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    for para in re.split(r"\n\s*\n", text):
        p = para.strip()
        if not p or p.startswith(("#", "!", "<", "|", "-", "*", ">", "[!")) or "create-next-app" in p:
            continue
        p = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", p)
        p = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", p)
        p = re.sub(r"[*_`<>]", "", p)
        p = " ".join(p.split())
        if len(p) > 20:
            return p if len(p) <= n else p[:n].rsplit(" ", 1)[0] + "..."
    return ""

def pick_projects(repos):
    out = []
    for r in repos:
        if r["name"] in EXCLUDE_REPOS: continue
        o = OVERRIDES.get(r["name"], {})
        desc = o.get("desc") or r.get("description") or readme_blurb((r.get("readme") or {}).get("text")) \
               or "A new ritual in progress."
        lang = (r.get("primaryLanguage") or {}).get("name")
        out.append(dict(repo=r["name"], url=r.get("url") or f"https://github.com/{USER}/{r['name']}",
                        title=o.get("title") or r["name"].replace("-", " "),
                        tag=o.get("tag") or (lang.upper() if lang else "REPO"),
                        desc=desc, info=r))
        if len(out) >= MAX_PROJECTS: break
    return out

def load_live():
    u = gql(MAIN_Q, {"login": USER})["user"]
    repos = u["repositories"]["nodes"]
    langs = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    cc = u["contributionsCollection"]
    weeks = [[(d["date"], d["contributionCount"]) for d in w["contributionDays"]] for w in cc["contributionCalendar"]["weeks"]]
    days = {}
    start = int(u["createdAt"][:4]); now = dt.datetime.now(dt.timezone.utc)
    for y in range(start, now.year + 1):
        data = gql(YEAR_Q, {"login": USER, "from": f"{y}-01-01T00:00:00Z", "to": f"{y}-12-31T23:59:59Z"})
        for w in data["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                days[d["date"]] = d["contributionCount"]
    for w in weeks:              # the last-year calendar is the freshest source
        for d, c in w: days[d] = c
    return dict(
        stars=sum(r["stargazerCount"] for r in repos),
        commits=cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        prs=u["pullRequests"]["totalCount"], issues=u["issues"]["totalCount"],
        contributed=u["repositoriesContributedTo"]["totalCount"],
        repos=u["repositories"]["totalCount"], followers=u["followers"]["totalCount"],
        year_total=cc["contributionCalendar"]["totalContributions"],
        weeks=weeks, days=days, langs=langs, projects=pick_projects(repos),
        updated=now.strftime("%d %b %Y %H:%M UTC"),
    )

def load_sample():
    rng = random.Random(42)
    today = dt.date(2026, 12, 16)
    start = today - dt.timedelta(days=today.weekday() + 1 + 52*7)
    days = {}
    d = dt.date(2024, 8, 1)
    while d <= today:
        busy = 0.55 if d.month in (5, 6, 10, 11, 12) else 0.25
        days[d.isoformat()] = rng.choice([1, 1, 2, 3, 4, 6, 9]) if rng.random() < busy else 0
        d += dt.timedelta(days=1)
    for k in range(8):
        days[(today - dt.timedelta(days=k)).isoformat()] = rng.randint(1, 8)
    weeks, d = [], start
    while d <= today:
        weeks.append([(x.isoformat(), days.get(x.isoformat(), 0))
                      for x in (d + dt.timedelta(days=i) for i in range(7)) if x <= today]); d += dt.timedelta(days=7)
    names = ["gym-assistant", "SolveFirst", "LaptopPrice-PredictionLaptopPrice",
             "Conventional-Vending-Machine-System-for-Blind-Box", "Smart-Lock-ESP32", "sea11-coding-practice",
             "SG-GameDev-2026", "SEA-Chan-Adventure"]
    langs_ = ["TypeScript", "TypeScript", "Jupyter Notebook", "SystemVerilog", "C++", "TypeScript", None, "C#"]
    homes = {"gym-assistant": "https://gym-assistant-coral.vercel.app",
             "LaptopPrice-PredictionLaptopPrice": "https://laptopprice-predictionlaptopprice.vercel.app"}
    repos = [dict(name=n, description=None, homepageUrl=homes.get(n), url=f"https://github.com/{USER}/{n}",
                  stargazerCount=0, pushedAt=f"2026-12-{15-i:02d}T00:00:00Z",
                  primaryLanguage={"name": l} if l else None) for i, (n, l) in enumerate(zip(names, langs_))]
    return dict(stars=0, commits=118, prs=0, issues=0, contributed=1, repos=18, followers=4,
                year_total=sum(c for w in weeks for _, c in w), weeks=weeks, days=days,
                langs={"TypeScript": 410000, "C#": 340000, "Python": 330000, "Jupyter Notebook": 200000,
                       "ShaderLab": 80000, "C++": 60000},
                projects=pick_projects(repos), updated="sample data")

def streaks(days):
    ds = sorted(days.items())
    limit = dt.datetime.now(dt.timezone.utc).date() + dt.timedelta(days=1)
    ds = [(k, c) for k, c in ds if dt.date.fromisoformat(k) <= limit]
    today = max(dt.date.fromisoformat(k) for k, _ in ds)
    total = sum(c for _, c in ds)
    longest = cur = 0; lstart = lend = cstart = None; run_start = None
    for k, c in ds:
        d = dt.date.fromisoformat(k)
        if c > 0:
            if cur == 0: run_start = d
            cur += 1
            if cur > longest: longest, lstart, lend = cur, run_start, d
        else:
            cur = 0
    # current streak: today may still be empty without breaking it
    cur = 0; d = today
    if days.get(d.isoformat(), 0) == 0: d -= dt.timedelta(days=1)
    cend = d
    while days.get(d.isoformat(), 0) > 0:
        cur += 1; cstart = d; d -= dt.timedelta(days=1)
    first = next((dt.date.fromisoformat(k) for k, c in ds if c > 0), today)
    return dict(total=total, first=first, today=today, longest=longest, lstart=lstart, lend=lend,
                current=cur, cstart=cstart, cend=cend)

# ─────────────────────────── panels ───────────────────────────
def header():
    W, H = 1000, 330
    rng = random.Random(3)
    cx, cy, R = 500, 150, 138
    b = [f'<rect width="{W}" height="{H}" rx="14" fill="{VOID}"/>',
         f'<rect width="{W}" height="{H}" rx="14" fill="url(#hdrglow)"/>',
         f'<rect width="{W}" height="{H}" rx="14" fill="url(#hex)" opacity=".45"/>']
    # circuit traces converging on the seal: technology feeding the magic
    k = 0
    for side in (-1, 1):
        for i, ang in enumerate([150, 165, 180, 195, 210]):
            a = math.radians(ang if side < 0 else 180 - ang)
            ex, ey = cx + (R + 4)*math.cos(a), cy + (R + 4)*math.sin(a)
            y0 = 40 + i*60 + rng.uniform(-8, 8)
            x0 = 0 if side < 0 else W
            xa = rng.uniform(60, 150) if side < 0 else W - rng.uniform(60, 150)
            dy = ey - y0
            xb = xa + (abs(dy) if side < 0 else -abs(dy))
            if (side < 0 and xb > ex - 20) or (side > 0 and xb < ex + 20):
                xb = ex - 20 if side < 0 else ex + 20
            pts = [(x0, y0), (xa, y0), (xb, ey), (ex, ey)]
            b.append(trace(pts, delay=k*1.3, dur=5.5 + (k % 3)*0.8)); k += 1
            b.append(f'<circle cx="{xa:.1f}" cy="{y0:.1f}" r="2" fill="{BLOOD}"/>')
    b.append(sigil(cx, cy, R, seed=11, opacity=.62))
    b.append(f'<circle cx="{cx}" cy="{cy}" r="{R+40}" fill="url(#halo)" class="breathe"/>')
    b.append(embers(rng, 26, 40, W - 40, H - 20))
    # name
    b.append(f'<g filter="url(#glow)" class="breathe" style="animation-duration:6s">'
             f'<text x="{cx+8}" y="{cy+30}" text-anchor="middle" class="cz" font-weight="900" font-size="92" '
             f'letter-spacing="16" fill="{GLOW}" opacity=".55">AFFEND</text></g>')
    b.append(f'<text x="{cx+8}" y="{cy+30}" text-anchor="middle" class="cz" font-weight="900" font-size="92" '
             f'letter-spacing="16" fill="url(#namefill)" stroke="{VOID}" stroke-width="1.5" paint-order="stroke">AFFEND</text>')
    b.append(f'<rect x="{cx-330}" y="{cy+48}" width="660" height="26" rx="13" fill="{VOID}" fill-opacity=".78"/>')
    b.append(f'<text x="{cx}" y="{cy+66}" text-anchor="middle" class="jb" font-size="13" letter-spacing="5" '
             f'fill="{ASH}">TECHNOMANCER  ·  HARDWARE × SOFTWARE  ·  SEA LAB</text>')
    # incantation crossfade
    n = len(INCANTATIONS); per = 4.0; T = n*per
    for i, s in enumerate(INCANTATIONS):
        b.append(f'<text x="{cx}" y="{H-34}" text-anchor="middle" class="jb" font-weight="700" font-size="17" '
                 f'fill="{EMBER}" style="opacity:{1 if i == 0 else 0};animation:inc {T}s cubic-bezier(.45,0,.55,1) infinite;'
                 f'animation-delay:{i*per - T:.1f}s">&gt; {esc(s)}</text>')
    b.insert(-n, f'<rect x="{cx-300}" y="{H-58}" width="600" height="34" rx="17" fill="{VOID}" fill-opacity=".78"/>')
    b.append(f'<rect x="{cx-200}" y="{H-20}" width="400" height="1.2" fill="url(#fadeline)"/>')
    a = per / T * 100
    css = (f"@keyframes inc{{0%{{opacity:0;transform:translateY(8px)}}{a*0.15:.2f}%{{opacity:1;transform:none}}"
           f"{a*0.85:.2f}%{{opacity:1;transform:none}}{a:.2f}%{{opacity:0;transform:translateY(-8px)}}100%{{opacity:0}}}}")
    b.append(frame_edges(W, H))
    defs = f"""
<radialGradient id="hdrglow" cx=".5" cy=".46" r=".62"><stop offset="0" stop-color="{CRIMSON}" stop-opacity=".55"/>
 <stop offset=".45" stop-color="#3b0000" stop-opacity=".5"/><stop offset="1" stop-color="{VOID}" stop-opacity="0"/></radialGradient>
<radialGradient id="halo"><stop offset=".6" stop-color="{GLOW}" stop-opacity="0"/><stop offset=".8" stop-color="{GLOW}" stop-opacity=".12"/>
 <stop offset="1" stop-color="{GLOW}" stop-opacity="0"/></radialGradient>
<linearGradient id="namefill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd6d6"/><stop offset=".35" stop-color="{EMBER}"/>
 <stop offset="1" stop-color="{BLOOD}"/></linearGradient>
<linearGradient id="fadeline"><stop offset="0" stop-color="{GLOW}" stop-opacity="0"/><stop offset=".5" stop-color="{GLOW}"/>
 <stop offset="1" stop-color="{GLOW}" stop-opacity="0"/></linearGradient>"""
    return svg(W, H, "".join(b), fonts=("cinzel-900", "jbm-400", "jbm-700"), css=css, defs=defs,
               label="Affend — Technomancer: Computer Engineering at Telkom University, SEA Lab")

def frame_edges(W, H):
    return (f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14" fill="none" stroke="url(#edge)" stroke-width="1.4"/>'
            f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14" fill="none" stroke="{GLOW}" stroke-width="2" '
            f'pathLength="100" class="orbit" filter="url(#soft)" style="animation-duration:16s"/>')

def about():
    W, H = 1000, 300
    b = [frame(W, H, "WHOAMI", pulse_delay=3)]
    code = [
        [("/* grimoire.h - the one who walks between silicon and code */", ASH)],
        [("typedef struct", GLOW), (" {", BONE)],
        [("    const char", EMBER), (" *name   = ", BONE), ('"Affend"', "#ffb3b3"), (";", BONE)],
        [("    const char", EMBER), (" *study  = ", BONE), ('"Computer Engineering, Telkom University"', "#ffb3b3"), (";", BONE)],
        [("    const char", EMBER), (" *lab    = ", BONE), ('"SEA Lab - Research Division"', "#ffb3b3"), (";", BONE)],
        [("    const char", EMBER), (" *role   = ", BONE), ('"Lab Assistant"', "#ffb3b3"), (";", BONE)],
        [("    const char", EMBER), (" *forge[]= ", BONE), ('{ "Embedded", "FPGA", "Web", "AI" }', "#ffb3b3"), (";", BONE)],
        [("} ", BONE), ("Technomancer", GLOW), (";", BONE)],
    ]
    for i, line in enumerate(code):
        y = 86 + i*24
        spans = "".join(f'<tspan fill="{c}">{esc(t)}</tspan>' for t, c in line)
        b.append(f'<text x="40" y="{y}" class="jb rise" font-size="13.5" xml:space="preserve" '
                 f'style="animation-delay:{0.15 + i*0.12:.2f}s">'
                 f'<tspan fill="{CRIMSON}">{i+1:>2}  </tspan>{spans}</text>')
    b.append(f'<rect x="73" y="{86+7*24-13}" width="8" height="16" fill="{GLOW}" class="blink"/>')
    # right side: sigil + honors
    b.append(sigil(830, 150, 86, seed=5, opacity=.35))
    honors = [("STACK 2026", "TOP 10 FINALIST · TEAM LEAD"), ("329 STUDENTS", "SERVED BY MY LAB TOOLS"),
              ("SEA LAB", "RESEARCH DIVISION"), ("BOTH REALMS", "HARDWARE × SOFTWARE")]
    for i, (a, c) in enumerate(honors):
        y = 82 + i*52
        b.append(f'<g class="rise" style="animation-delay:{0.5 + i*0.15:.2f}s">'
                 f'<rect x="700" y="{y}" width="260" height="42" rx="8" fill="{VOID}" fill-opacity=".75" stroke="{CRIMSON}"/>'
                 f'<rect x="700" y="{y}" width="3" height="42" fill="{GLOW}"/>'
                 f'<text x="716" y="{y+18}" class="cz" font-weight="700" font-size="14" letter-spacing="2" fill="{BONE}">{esc(a)}</text>'
                 f'<text x="716" y="{y+34}" class="jb" font-size="11" letter-spacing="1" fill="{ASH}">{esc(c)}</text></g>')
    css = ".blink{animation:blink 1.2s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
    return svg(W, H, "".join(b), css=css, label="About Affend")

def skills():
    W = 1000
    col_w, pad, chip_h, gap = 452, 24, 34, 10
    groups = []
    for gi, (name, items) in enumerate(SKILLS):
        # flow layout of chips inside the group box
        x, y, rows = 0, 0, 1
        placed = []
        for slug, label in items:
            w = 40 + len(label)*7.9
            if x + w > col_w - 2*pad:
                x, y, rows = 0, y + chip_h + gap, rows + 1
            placed.append((x, y, w, slug, label)); x += w + gap
        groups.append((name, placed, 48 + rows*(chip_h + gap) + 8))
    row_h = [max(groups[0][2], groups[1][2]), max(groups[2][2], groups[3][2])]
    H = 70 + row_h[0] + 18 + row_h[1] + 28
    b = [frame(W, H, "ARSENAL OF SPELLS", pulse_delay=7)]
    n = 0
    for gi, (name, placed, gh) in enumerate(groups):
        gx = 32 + (gi % 2)*(col_w + 32); gy = 66 + (0 if gi < 2 else row_h[0] + 18)
        hgt = row_h[gi // 2]
        b.append(f'<rect x="{gx}" y="{gy}" width="{col_w}" height="{hgt}" rx="10" fill="{VOID}" fill-opacity=".55" '
                 f'stroke="{IRON}" stroke-width="1.2"/>')
        b.append(f'<text x="{gx+pad}" y="{gy+30}" class="cz" font-weight="700" font-size="13" letter-spacing="3" fill="{EMBER}">{esc(name)}</text>')
        b.append(f'<line x1="{gx+pad}" y1="{gy+38}" x2="{gx+col_w-pad}" y2="{gy+38}" stroke="{CRIMSON}" stroke-opacity=".5"/>')
        for (x, y, w, slug, label) in placed:
            X, Y = gx + pad + x, gy + 50 + y
            b.append(f'<g class="rise" style="animation-delay:{0.1 + n*0.035:.3f}s">'
                     f'<rect x="{X:.1f}" y="{Y}" width="{w:.1f}" height="{chip_h}" rx="7" fill="{DUSK}" stroke="{CRIMSON}" stroke-width="1"/>'
                     f'{icon(slug, X+10, Y+9, 16, EMBER)}'
                     f'<text x="{X+33:.1f}" y="{Y+22}" class="jb" font-size="13" fill="{BONE}">{esc(label)}</text></g>')
            n += 1
        # shimmer sweeping across the group
        b.append(f'<rect x="{gx}" y="{gy}" width="{col_w}" height="{hgt}" rx="10" fill="url(#shimmer)" '
                 f'class="shim" style="animation-delay:-{gi*1.7:.1f}s"/>')
    css = (".shim{animation:shim 7s cubic-bezier(.45,0,.55,1) infinite}"
           "@keyframes shim{0%{transform:translateX(-480px)}60%,100%{transform:translateX(480px)}}")
    defs = (f'<linearGradient id="shimmer" x1="0" y1="0" x2="1" y2="0"><stop offset=".35" stop-color="{GLOW}" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="{GLOW}" stop-opacity=".09"/><stop offset=".65" stop-color="{GLOW}" stop-opacity="0"/></linearGradient>')
    return svg(W, H, "".join(b), css=css, defs=defs, label="Skills of Affend")

def stats_card(D):
    W, H = 490, 230
    b = [frame(W, H, "ARCANE METRICS", pulse_delay=2)]
    rows = [("Total stars earned", D["stars"]), ("Commits (last year)", D["commits"]),
            ("Pull requests", D["prs"]), ("Issues opened", D["issues"]),
            ("Repos contributed to", D["contributed"]), ("Public repositories", D["repos"])]
    for i, (k, v) in enumerate(rows):
        y = 84 + i*24
        b.append(f'<g class="rise" style="animation-delay:{0.1 + i*0.1:.1f}s">'
                 f'<rect x="32" y="{y-9}" width="7" height="7" fill="none" stroke="{GLOW}" transform="rotate(45 35.5 {y-5.5})"/>'
                 f'<text x="50" y="{y}" class="jb" font-size="13" fill="{ASH}">{esc(k)}</text>'
                 f'<text x="300" y="{y}" class="jb" font-weight="700" font-size="14" fill="{BONE}" text-anchor="end">{fmt(v)}</text></g>')
    # ring: active days this year
    year_days = [c for w in D["weeks"] for _, c in w]
    active = sum(1 for c in year_days if c > 0); frac = active / max(1, len(year_days))
    cx, cy, r = 395, 132, 52
    circ = 2*math.pi*r
    b.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{DUSK}" stroke-width="9"/>')
    b.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="url(#barg)" stroke-width="9" stroke-linecap="round" '
             f'stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ*(1-frac):.1f}" transform="rotate(-90 {cx} {cy})" '
             f'/>')
    rng = random.Random(9)
    b.append('<g class="spin" style="animation-duration:50s">')
    for k in range(16):
        a = 360*k/16; x, y = cx + (r+17)*math.cos(math.radians(a)), cy + (r+17)*math.sin(math.radians(a))
        b.append(f'<path d="{rune(rng, .55)}" transform="translate({x:.1f} {y:.1f}) rotate({a+90:.0f})" fill="none" '
                 f'stroke="{BLOOD}" stroke-width="1.1" stroke-linecap="round"/>')
    b.append('</g>')
    b.append(f'<text x="{cx}" y="{cy+4}" text-anchor="middle" class="cz" font-weight="700" font-size="26" fill="{BONE}">{round(frac*100)}%</text>'
             f'<text x="{cx}" y="{cy+22}" text-anchor="middle" class="jb" font-size="9.5" letter-spacing="1.5" fill="{ASH}">ACTIVE DAYS</text>'
             f'<text x="{cx}" y="{H-22}" text-anchor="middle" class="jb" font-size="11" fill="{EMBER}">{fmt(D["year_total"])} contributions / yr</text>')
    css = f"@keyframes ring{{from{{stroke-dashoffset:{circ:.1f}}}}}"
    return svg(W, H, "".join(b), css=css, label="GitHub stats for Affend")

def langs_card(D, exclude=()):
    W, H = 490, 230
    b = [frame(W, H, "DOMINANT TONGUES", pulse_delay=9)]
    items = sorted(((k, v) for k, v in D["langs"].items() if k not in exclude), key=lambda kv: -kv[1])
    total = sum(v for _, v in items) or 1
    top = items[:6]
    shades = [GLOW, EMBER, "#e03030", BLOOD, "#9a0a0a", CRIMSON]
    for i, (name, v) in enumerate(top):
        pct = v / total*100
        y = 78 + i*24
        b.append(f'<text x="32" y="{y+4}" class="jb rise" font-size="12.5" fill="{BONE}" style="animation-delay:{i*0.1:.1f}s">{esc(name)}</text>'
                 f'<rect x="150" y="{y-6}" width="260" height="10" rx="5" fill="{DUSK}"/>'
                 f'<rect x="150" y="{y-6}" width="{max(6, 260*pct/max(1e-9, top[0][1]/total*100)):.1f}" height="10" rx="5" '
                 f'fill="{shades[i]}" class="grow" style="animation-delay:{0.2 + i*0.12:.2f}s"/>'
                 f'<text x="458" y="{y+4}" class="jb rise" font-size="12" text-anchor="end" fill="{ASH}" '
                 f'style="animation-delay:{0.4 + i*0.1:.1f}s">{pct:.1f}%</text>')
    return svg(W, H, "".join(b), label="Most used languages of Affend")

def streak_card(D):
    W, H = 1000, 210
    S = streaks(D["days"])
    f = lambda d: d.strftime("%d %b %Y") if d else "-"
    b = [frame(W, H, "BLOOD PACT · STREAK", pulse_delay=5)]
    cols = [(180, fmt(S["total"]), "TOTAL CONTRIBUTIONS", f"{f(S['first'])} - present"),
            (500, str(S["current"]), "CURRENT STREAK", f"{f(S['cstart'])} - {f(S['cend'])}" if S["current"] else "rekindle today"),
            (820, str(S["longest"]), "LONGEST STREAK", f"{f(S['lstart'])} - {f(S['lend'])}")]
    for i, (x, big, lab, sub) in enumerate(cols):
        if i == 1:
            b.append(sigil(x, 108, 44, seed=21, opacity=.38))
        glow = ' filter="url(#glow)"' if i == 1 else ''
        b.append(f'<text x="{x}" y="122" text-anchor="middle" class="cz" font-weight="700" font-size="{38 if i==1 else 34}" '
                 f'fill="{GLOW if i==1 else BONE}"{glow}>{big}</text>'
                 f'<text x="{x}" y="166" text-anchor="middle" class="jb" font-weight="700" font-size="12" letter-spacing="2" fill="{EMBER}">{lab}</text>'
                 f'<text x="{x}" y="185" text-anchor="middle" class="jb" font-size="11" fill="{ASH}">{esc(sub)}</text>')
    for x in (340, 660):
        b.append(f'<line x1="{x}" y1="76" x2="{x}" y2="172" stroke="{CRIMSON}" stroke-opacity=".6"/>'
                 f'<rect x="{x-3}" y="121" width="6" height="6" fill="{GLOW}" transform="rotate(45 {x} 124)" class="breathe"/>')
    return svg(W, H, "".join(b), fonts=("cinzel-700", "jbm-400", "jbm-700"), label="Contribution streak of Affend")

def heatmap(D):
    W, H = 1000, 250
    weeks = D["weeks"][-53:]
    cell, gapc = 13, 3.2
    gx0 = (W - len(weeks)*(cell + gapc)) / 2 + 14; gy0 = 84
    mx = max([c for w in weeks for _, c in w] + [1])
    def lvl(c):
        if c == 0: return 0
        q = c / mx
        return 1 if q < .25 else 2 if q < .5 else 3 if q < .75 else 4
    b = [frame(W, H, "BLOOD LEDGER · LAST 12 MONTHS", pulse_delay=11)]
    last_m = None
    for wi, w in enumerate(weeks):
        x = gx0 + wi*(cell + gapc)
        m = w[0][0][:7]
        if m != last_m and wi < len(weeks) - 2:
            b.append(f'<text x="{x:.1f}" y="{gy0-10}" class="jb" font-size="10.5" fill="{ASH}">'
                     f'{dt.date.fromisoformat(w[0][0]).strftime("%b")}</text>')
            last_m = m
        for di, (date, c) in enumerate(w):
            dow = dt.date.fromisoformat(date).isoweekday() % 7
            L = lvl(c)
            b.append(f'<rect x="{x:.1f}" y="{gy0 + dow*(cell+gapc):.1f}" width="{cell}" height="{cell}" rx="2.5" '
                     f'fill="{LEVELS[L]}" class="cell" style="animation-delay:{wi*0.022:.3f}s"'
                     f'{f" stroke=\"{EMBER}\" stroke-width=\".6\"" if L == 4 else ""}><title>{date}: {c}</title></rect>')
    for di, lab in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        b.append(f'<text x="{gx0-8:.1f}" y="{gy0 + di*(cell+gapc) + 10:.1f}" text-anchor="end" class="jb" font-size="10" fill="{ASH}">{lab}</text>')
    gw = len(weeks)*(cell + gapc)
    b.append(f'<rect x="{gx0-30:.1f}" y="{gy0-4}" width="60" height="{7*(cell+gapc)+4:.1f}" fill="url(#scan)" class="scan"/>')
    ly = gy0 + 7*(cell + gapc) + 24
    b.append(f'<text x="{gx0:.1f}" y="{ly}" class="jb" font-size="11" fill="{ASH}">{fmt(D["year_total"])} contributions in the last year</text>')
    lx = gx0 + gw - 5*(cell + 4) - 40
    b.append(f'<text x="{lx-8:.1f}" y="{ly}" text-anchor="end" class="jb" font-size="10.5" fill="{ASH}">Less</text>')
    for i, c in enumerate(LEVELS):
        b.append(f'<rect x="{lx + i*(cell+4):.1f}" y="{ly-11}" width="{cell}" height="{cell}" rx="2.5" fill="{c}"/>')
    b.append(f'<text x="{lx + 5*(cell+4) + 4:.1f}" y="{ly}" class="jb" font-size="10.5" fill="{ASH}">More</text>')
    css = (".cell{}"
           "@keyframes cell{from{opacity:0}to{opacity:1}}"
           f".scan{{mix-blend-mode:screen;animation:scan 9s cubic-bezier(.45,0,.55,1) infinite;animation-delay:1.5s;opacity:0}}"
           f"@keyframes scan{{0%{{transform:translateX(0);opacity:0}}8%{{opacity:1}}55%{{transform:translateX({gw:.0f}px);opacity:1}}"
           f"62%,100%{{transform:translateX({gw:.0f}px);opacity:0}}}}")
    defs = (f'<linearGradient id="scan" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{GLOW}" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="{GLOW}" stop-opacity=".35"/><stop offset="1" stop-color="{GLOW}" stop-opacity="0"/></linearGradient>')
    return svg(W, H, "".join(b), css=css, defs=defs, label="Contribution calendar of Affend")

def project_card(p, i):
    W, H = 490, 168
    info = p["info"]
    b = [frame(W, H, None, hexgrid=True, pulse_delay=i*1.9)]
    b.append(mini_sigil(36, 40, 10))
    title = p["title"] if len(p["title"]) <= 24 else p["title"][:23] + "…"
    b.append(f'<text x="56" y="46" class="cz" font-weight="700" font-size="18" letter-spacing="1.5" fill="{BONE}">{esc(title)}</text>')
    tw = 18 + len(p["tag"])*6.9
    b.append(f'<rect x="{W-28-tw:.1f}" y="27" width="{tw:.1f}" height="22" rx="11" fill="{DUSK}" stroke="{BLOOD}"/>'
             f'<text x="{W-28-tw/2:.1f}" y="42" text-anchor="middle" class="jb" font-weight="700" font-size="10.5" letter-spacing="1" fill="{EMBER}">{esc(p["tag"])}</text>')
    b.append(f'<line x1="26" y1="62" x2="{W-26}" y2="62" stroke="{CRIMSON}" stroke-opacity=".55"/>')
    for li, line in enumerate(wrap(p["desc"], 60)[:3]):
        b.append(f'<text x="28" y="{86 + li*19}" class="jb" font-size="12" fill="{ASH}">{esc(line)}</text>')
    fy = H - 22
    lang = (info.get("primaryLanguage") or {}).get("name") or "-"
    home = (info.get("homepageUrl") or "").replace("https://", "").replace("http://", "").rstrip("/")
    right = f"live: {home}" if home else f"updated {info.get('pushedAt', '')[:10]}"
    if len(right) > 38: right = right[:37] + "…"
    b.append(f'<circle cx="34" cy="{fy-4}" r="5" fill="{GLOW}" class="breathe"/>'
             f'<text x="46" y="{fy}" class="jb" font-size="11.5" fill="{BONE}">{esc(lang)}</text>'
             f'<path d="M180 {fy-12} l3 6.2 6.8 1 -4.9 4.8 1.2 6.8 -6.1 -3.2 -6.1 3.2 1.2 -6.8 -4.9 -4.8 6.8 -1z" '
             f'fill="none" stroke="{EMBER}" stroke-width="1.2"/>'
             f'<text x="196" y="{fy}" class="jb" font-size="11.5" fill="{BONE}">{info.get("stargazerCount", 0)}</text>'
             f'<text x="{W-28}" y="{fy}" text-anchor="end" class="jb" font-size="11" fill="{EMBER if home else ASH}">{esc(right)}</text>')
    return svg(W, H, "".join(b), label=f"Project: {p['title']}")

def button(label, slug):
    W, H = 240, 54
    b = [frame(W, H, None, hexgrid=False, pulse_delay=len(label)),
         icon(slug, 26, 15, 24, GLOW),
         f'<text x="64" y="34" class="cz" font-weight="700" font-size="16" letter-spacing="3" fill="{BONE}">{esc(label)}</text>']
    return svg(W, H, "".join(b), fonts=("cinzel-700",), label=label)

def footer():
    W, H = 1000, 175
    rng = random.Random(5)
    b = [f'<rect width="{W}" height="{H}" rx="14" fill="{VOID}"/>',
         f'<rect width="{W}" height="{H}" rx="14" fill="url(#ftglow)"/>',
         f'<rect width="{W}" height="{H}" rx="14" fill="url(#hex)" opacity=".4"/>']
    for i, y in enumerate((40, 75, 110)):
        b.append(trace([(0, y), (180 + i*30, y), (220 + i*30, 75), (430, 75)], delay=i*1.7, dur=6))
        b.append(trace([(W, y), (W - 180 - i*30, y), (W - 220 - i*30, 75), (570, 75)], delay=i*1.7 + .8, dur=6))
    b.append(sigil(500, 75, 58, seed=13))
    b.append(embers(rng, 14, 60, W - 60, H - 10, rise=(50, 100)))
    b.append(f'<text x="500" y="{H-12}" text-anchor="middle" class="jb" font-size="11.5" letter-spacing="1.5" fill="{ASH}">'
             f'IN THE DARK BETWEEN THE TRANSISTOR AND THE TEMPLATE, SOMETHING COMPILES.</text>')
    b.append(frame_edges(W, H))
    defs = (f'<radialGradient id="ftglow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{CRIMSON}" stop-opacity=".5"/>'
            f'<stop offset="1" stop-color="{VOID}" stop-opacity="0"/></radialGradient>')
    return svg(W, H, "".join(b), fonts=("jbm-400",), defs=defs, label="Footer seal")

def summoning(D):
    """The technomancer raises the commit legion: one iron construct per week of the last year,
    as tall as that week's contributions, rising as the spell wave sweeps across the ledger."""
    W, H, T = 1000, 340, 14.0
    G = 266                                   # ground line
    weeks = D["weeks"][-53:]
    totals = [sum(c for _, c in w) for w in weeks]
    mx = max(totals + [1])
    x0, x1 = 150, 978
    step = (x1 - x0) / len(weeks)
    wave_a, wave_b = 1.4, 7.4                 # spell sweep start/end (s)
    pct = lambda t: f"{t / T * 100:.2f}%"
    css, b = [], [frame(W, H, "THE SUMMONING · COMMIT LEGION", pulse_delay=13)]

    # ground glow + ledger strip (the daily calendar the legion rises from)
    b.append(f'<rect x="20" y="{G-40}" width="{W-40}" height="60" fill="url(#groundglow)"/>')
    for wi, w in enumerate(weeks):
        cx = x0 + wi*step
        for date, c in w:
            dow = dt.date.fromisoformat(date).isoweekday() % 7
            L = 0 if c == 0 else 1 if c/mx*7 < 1 else 2 if c/mx*7 < 2 else 3 if c/mx*7 < 3.5 else 4
            b.append(f'<rect x="{cx-5:.1f}" y="{G+6+dow*4.6:.1f}" width="10.5" height="3.6" rx="1" fill="{LEVELS[L]}"/>')
    b.append(f'<line x1="24" y1="{G}" x2="{W-24}" y2="{G}" stroke="{BLOOD}" stroke-width="1.6"/>'
             f'<line x1="24" y1="{G}" x2="{W-24}" y2="{G}" stroke="{GLOW}" stroke-width="3" opacity=".35" filter="url(#soft)"/>')

    # legion
    b.append(f'<g clip-path="url(#aboveground)">')
    for wi, tot in enumerate(totals):
        if tot == 0:
            continue
        q = tot / mx
        L = 1 if q < .25 else 2 if q < .5 else 3 if q < .75 else 4
        h = 34 + L*21
        cx = x0 + wi*step
        ti = wave_a + (wave_b - wave_a) * wi / max(1, len(weeks) - 1)
        name = f"rise{wi}"
        css.append(f"@keyframes {name}{{0%,{pct(ti)}{{transform:translateY({h+6}px)}}"
                   f"{pct(ti+0.9)}{{transform:translateY(0)}}{pct(11.6)}{{transform:translateY(0)}}"
                   f"{pct(12.9)},100%{{transform:translateY({h+6}px)}}}}"
                   f"@keyframes eye{wi}{{0%,{pct(ti+0.7)}{{opacity:0}}{pct(ti+1.0)}{{opacity:1}}"
                   f"{pct(11.4)}{{opacity:1}}{pct(12.2)},100%{{opacity:0}}}}")
        b.append(f'<g style="animation:{name} {T}s cubic-bezier(.22,1,.36,1) infinite">{construct(cx, G, h, L, wi)}</g>')
    b.append('</g>')

    # caster
    b.append(caster(78, G))
    # spell beam + wave front
    bx, by = 96, G - 152
    b.append(f'<rect x="{bx}" y="{by-1.5}" width="{x1+10-bx}" height="3" fill="url(#beam)" class="beam"/>'
             f'<rect x="{bx}" y="{by-5}" width="{x1+10-bx}" height="10" fill="url(#beam)" class="beam" opacity=".35" filter="url(#soft)"/>')
    b.append(f'<g class="wave"><rect x="{x0-16}" y="{by}" width="32" height="{G-by+4}" fill="url(#front)"/>'
             f'<ellipse cx="{x0}" cy="{G}" rx="20" ry="5" fill="none" stroke="{GLOW}" stroke-width="1.5"/>'
             f'<circle cx="{x0}" cy="{by}" r="4" fill="{GLOW}" filter="url(#glow)"/></g>')
    s0 = (x0 - bx) / (x1 + 10 - bx)
    css.append(f".beam{{transform-box:fill-box;transform-origin:left center;animation:beam {T}s linear infinite}}"
               f"@keyframes beam{{0%,{pct(wave_a-0.3)}{{transform:scaleX({s0:.3f});opacity:0}}"
               f"{pct(wave_a)}{{transform:scaleX({s0:.3f});opacity:1}}{pct(wave_b)}{{transform:scaleX(1);opacity:1}}"
               f"{pct(wave_b+0.8)},100%{{transform:scaleX(1);opacity:0}}}}"
               f".wave{{opacity:0;animation:wave {T}s linear infinite}}"
               f"@keyframes wave{{0%,{pct(wave_a-0.3)}{{transform:translateX(0);opacity:0}}"
               f"{pct(wave_a)}{{transform:translateX(0);opacity:1}}{pct(wave_b)}{{transform:translateX({x1-x0:.0f}px);opacity:1}}"
               f"{pct(wave_b+0.6)},100%{{transform:translateX({x1-x0:.0f}px);opacity:0}}}}"
               f".cast{{animation:cast {T}s ease-in-out infinite}}"
               f"@keyframes cast{{0%{{opacity:.35}}{pct(wave_a)}{{opacity:1}}{pct(wave_b+0.5)}{{opacity:1}}{pct(12.5)},100%{{opacity:.35}}}}")
    b.append(embers(random.Random(17), 18, 140, W - 30, G - 4, rise=(40, 110)))
    b.append(f'<text x="{W-30}" y="{H-14}" text-anchor="end" class="jb" font-size="10.5" fill="{ASH}">'
             f'one construct per week · height = contributions · {fmt(D["year_total"])} in the last year</text>')
    defs = (f'<clipPath id="aboveground"><rect x="0" y="0" width="{W}" height="{G}"/></clipPath>'
            f'<linearGradient id="groundglow" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CRIMSON}" stop-opacity="0"/>'
            f'<stop offset=".66" stop-color="{CRIMSON}" stop-opacity=".35"/><stop offset="1" stop-color="{CRIMSON}" stop-opacity="0"/></linearGradient>'
            f'<linearGradient id="beam" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{GLOW}"/>'
            f'<stop offset=".9" stop-color="{EMBER}"/><stop offset="1" stop-color="#ffd6d6"/></linearGradient>'
            f'<linearGradient id="front" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{GLOW}" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="{GLOW}" stop-opacity=".45"/><stop offset="1" stop-color="{GLOW}" stop-opacity="0"/></linearGradient>'
            f'<linearGradient id="metal" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#3a1616"/>'
            f'<stop offset=".45" stop-color="#1c0808"/><stop offset="1" stop-color="#0a0202"/></linearGradient>')
    return svg(W, H, "".join(b), fonts=("cinzel-700", "jbm-400"), css="".join(css), defs=defs,
               label="A technomancer summons a legion of constructs, one per week of contributions")

def construct(cx, G, h, L, wi):
    """An original iron sentinel-construct, taller for busier weeks."""
    leg = h*0.26; top = G - h; sh = G - leg - (h - leg)*0.72   # shoulder line
    w2, wa = 7.6 + L*0.6, 4.8                                   # half widths: shoulders, waist
    p = []
    p.append(f'<rect x="{cx-3.6:.1f}" y="{G-leg:.1f}" width="2.6" height="{leg:.1f}" fill="url(#metal)"/>'
             f'<rect x="{cx+1:.1f}" y="{G-leg:.1f}" width="2.6" height="{leg:.1f}" fill="url(#metal)"/>')
    p.append(f'<path d="M{cx-wa:.1f} {G-leg:.1f} L{cx-w2:.1f} {sh:.1f} L{cx+w2:.1f} {sh:.1f} L{cx+wa:.1f} {G-leg:.1f} Z" '
             f'fill="url(#metal)" stroke="{CRIMSON}" stroke-width=".7"/>')
    p.append(f'<path d="M{cx-w2-2.5:.1f} {sh+3:.1f} L{cx-w2:.1f} {sh-2:.1f} L{cx-w2+3:.1f} {sh:.1f} Z M{cx+w2+2.5:.1f} {sh+3:.1f} '
             f'L{cx+w2:.1f} {sh-2:.1f} L{cx+w2-3:.1f} {sh:.1f} Z" fill="#2b1010" stroke="{BLOOD}" stroke-width=".6"/>')
    p.append(f'<line x1="{cx:.1f}" y1="{sh+3:.1f}" x2="{cx:.1f}" y2="{G-leg-2:.1f}" stroke="{BLOOD}" stroke-width=".6" opacity=".8"/>')
    hh = 7 + L*0.6
    p.append(f'<rect x="{cx-3.8:.1f}" y="{top:.1f}" width="7.6" height="{hh:.1f}" rx="1.5" fill="#241010" stroke="{CRIMSON}" stroke-width=".6"/>')
    if L == 4:
        p.append(f'<path d="M{cx-2:.1f} {top:.1f} L{cx:.1f} {top-6:.1f} L{cx+2:.1f} {top:.1f} Z" fill="{BLOOD}"/>')
    p.append(f'<rect x="{cx-2.8:.1f}" y="{top+hh*0.45:.1f}" width="5.6" height="1.6" fill="{GLOW}" '
             f'style="animation:eye{wi} 14s linear infinite"/>')
    p.append(f'<circle cx="{cx:.1f}" cy="{sh+6:.1f}" r="1.3" fill="{EMBER}" style="animation:eye{wi} 14s linear infinite"/>')
    return "".join(p)

def caster(cx, G):
    """Original hooded technomancer: armoured pauldrons, robe, arms raised to the seal."""
    t = G - 122
    p = [f'<g>']
    p.append(f'<path d="M{cx-26} {G} L{cx-14} {t+60} L{cx-12} {t+36} Q{cx} {t+26} {cx+12} {t+36} L{cx+14} {t+60} L{cx+26} {G} '
             f'L{cx+18} {G-6} L{cx+10} {G} L{cx+2} {G-7} L{cx-6} {G} L{cx-14} {G-6} Z" fill="url(#metal)" stroke="{CRIMSON}" stroke-width="1"/>')
    p.append(f'<path d="M{cx-12} {t+60} L{cx} {t+52} L{cx+12} {t+60} L{cx+8} {t+96} L{cx-8} {t+96} Z" fill="#160606" stroke="{BLOOD}" stroke-width=".8"/>')
    for s in (-1, 1):
        p.append(f'<path d="M{cx+s*10} {t+36} L{cx+s*24} {t+40} L{cx+s*22} {t+50} L{cx+s*11} {t+46} Z" fill="#2b1010" stroke="{BLOOD}" stroke-width="1"/>')
        p.append(f'<path d="M{cx+s*20} {t+42} L{cx+s*25} {t+10} L{cx+s*16} {t-16}" fill="none" stroke="#2b1010" stroke-width="5" stroke-linecap="round"/>'
                 f'<path d="M{cx+s*20} {t+42} L{cx+s*25} {t+10} L{cx+s*16} {t-16}" fill="none" stroke="{CRIMSON}" stroke-width="1" stroke-linecap="round"/>')
        p.append(f'<circle cx="{cx+s*16}" cy="{t-16}" r="2.8" fill="{GLOW}" filter="url(#glow)" class="cast"/>')
    p.append(f'<path d="M{cx-11} {t+38} Q{cx-13} {t+12} {cx} {t+8} Q{cx+13} {t+12} {cx+11} {t+38} Q{cx} {t+32} {cx-11} {t+38} Z" '
             f'fill="#1a0707" stroke="{BLOOD}" stroke-width="1"/>')
    p.append(f'<path d="M{cx-6} {t+30} Q{cx} {t+16} {cx+6} {t+30} Z" fill="{VOID}"/>')
    p.append(f'<rect x="{cx-4.5}" y="{t+24}" width="3" height="1.6" fill="{GLOW}" class="cast"/>'
             f'<rect x="{cx+1.5}" y="{t+24}" width="3" height="1.6" fill="{GLOW}" class="cast"/>')
    p.append('</g>')
    p.append(f'<g class="cast">{sigil(cx, t - 30, 22, seed=29)}</g>')
    return "".join(p)

def readme(D):
    cards = "\n".join(f'<a href="{p["url"]}"><img src="assets/forged/project-{p["repo"].lower()}.svg" width="49.5%" alt="{esc(p["title"])}"/></a>'
                      for p in D["projects"])
    return f"""<!-- Generated by scripts/forge.py ({D['updated']}). Edit the script, not this file. -->

<a href="https://github.com/{USER}"><img src="assets/forged/header.svg" width="100%" alt="Affend — Technomancer"/></a>

<img src="assets/forged/about.svg" width="100%" alt="About Affend"/>

<img src="assets/forged/skills.svg" width="100%" alt="Skills"/>

{cards}

<img src="assets/forged/stats.svg" width="49.5%" alt="GitHub stats"/>
<img src="assets/forged/langs.svg" width="49.5%" alt="Top languages"/>

<img src="assets/forged/streak.svg" width="100%" alt="Contribution streak"/>

<img src="assets/forged/heatmap.svg" width="100%" alt="Contribution calendar"/>

<img src="assets/forged/summoning.svg" width="100%" alt="A technomancer summons a legion of constructs from the contribution ledger"/>

<p align="center">
  <a href="https://affend.github.io"><img src="assets/forged/btn-portfolio.svg" width="32.5%" alt="Portfolio"/></a>
  <a href="https://github.com/{USER}?tab=repositories"><img src="assets/forged/btn-github.svg" width="32.5%" alt="GitHub"/></a>
  <a href="https://github.com/sealabtelu"><img src="assets/forged/btn-sealab.svg" width="32.5%" alt="SEA Lab"/></a>
</p>

<img src="assets/forged/footer.svg" width="100%" alt="Seal"/>
"""

# ─────────────────────────── main ───────────────────────────
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    D = load_sample() if OFFLINE else load_live()
    for old in list(OUT.glob("project-*.svg")) + list(OUT.glob("snake*.svg")):
        old.unlink()
    files = {
        "header.svg": header(), "about.svg": about(), "skills.svg": skills(),
        "stats.svg": stats_card(D), "langs.svg": langs_card(D),
        "streak.svg": streak_card(D), "heatmap.svg": heatmap(D), "summoning.svg": summoning(D),
        "footer.svg": footer(),
        "btn-portfolio.svg": button("PORTFOLIO", "@cloud"),
        "btn-github.svg": button("GITHUB", "git"),
        "btn-sealab.svg": button("SEA LAB", "@chip"),
    }
    for i, p in enumerate(D["projects"]):
        files[f"project-{p['repo'].lower()}.svg"] = project_card(p, i)
    for name, content in files.items():
        (OUT / name).write_text(content, encoding="utf-8")
    (ROOT / "README.md").write_text(readme(D), encoding="utf-8")
    print(f"forged {len(files)} sigils + README.md ({len(D['projects'])} projects)")

if __name__ == "__main__":
    main()
