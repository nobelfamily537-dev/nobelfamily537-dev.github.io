"""Rebuild anipix.me/all-posts.html from every post on the site.

Blog articles are read from this repo's own blog/articles folder. Orbit articles
are read from the space repo through the public API, so no second checkout and no
cross-repo token are needed.

Sorted newest first. The date is the one printed in the article; if that is
missing or in the future (some Orbit pieces are about events that have not
happened yet), the file's last commit date is used instead.
"""
import os, re, json, subprocess, glob, html as H
from datetime import datetime, date

TODAY = date.today()
MONTHS = {m: i+1 for i, m in enumerate(["January","February","March","April","May","June",
          "July","August","September","October","November","December"])}
SPACE_REPO = "nobelfamily537-dev/orbit-space"

def gh(*a):
    return subprocess.run(["gh","api"]+list(a), capture_output=True, text=True).stdout

def parse_date(txt):
    m = re.search(r'(\d{1,2})\s+([A-Z][a-z]+)\s+(\d{4})', txt or "")
    if not m: return None
    d, mo, y = int(m.group(1)), MONTHS.get(m.group(2)), int(m.group(3))
    if not mo: return None
    try:
        dt = datetime(y, mo, d).date()
        return dt if dt <= TODAY else None
    except Exception:
        return None

def remote_git_date(repo, path):
    """Last commit date for a file, used when the page's own date cannot be read.
    Hindi pages print the month in Devanagari, which the English month table
    cannot match."""
    out = gh(f"repos/{repo}/commits?path={path}&per_page=1")
    try:
        return datetime.strptime(json.loads(out)[0]["commit"]["committer"]["date"][:10], "%Y-%m-%d").date()
    except Exception:
        return None

def meta(html):
    t = re.search(r'<title>(.*?)</title>', html, re.S)
    title = re.sub(r'\s+',' ', t.group(1)).strip() if t else ""
    title = re.sub(r'\s*[|–-]\s*AniPix.*$', '', title).strip()
    d = re.search(r'<meta name="description" content="([^"]*)"', html)
    desc = (d.group(1) if d else "").strip()
    pm = re.search(r'class="post-meta".{0,200}', html, re.S) or re.search(r'class="meta".{0,200}', html, re.S)
    dt = parse_date(pm.group(0) if pm else "") or parse_date(html[:6000])
    og = re.search(r'<meta property="og:image" content="([^"]+)"', html)
    img = og.group(1) if og else ""
    if not img:
        m = re.search(r'class="posthero"[^>]*>\s*<img[^>]+src="([^"]+)"', html, re.S)
        if m: img = m.group(1)
    if not img:
        for c in re.findall(r'<img[^>]+src="([^"]+)"', html):
            if not re.search(r'logo|mark|icon|favicon', c, re.I):
                img = c; break
    return H.unescape(title), H.unescape(desc), dt, img

def fix_blog(i):
    if i.startswith("http"): return i
    if i.startswith("../assets/"): return i.replace("../assets/", "/blog/assets/")
    if i.startswith("assets/"): return "/blog/" + i
    return ""

def fix_space(i):
    if i.startswith("http"): return i
    return "https://space.anipix.me/" + i.replace("../../","").replace("../","")

posts = []
for p in glob.glob("blog/articles/*.html"):
    s = open(p, encoding="utf-8").read()
    title, desc, dt, img = meta(s)
    if not dt: continue
    slug = os.path.basename(p)[:-5]
    posts.append(dict(title=title, desc=desc[:180], date=dt.isoformat(), src="Blog",
                      url=f"/blog/articles/{slug}.html", img=fix_blog(img) if img else ""))

for folder, src, urlpart in (("articles","Space","articles"), ("hi/articles","Space HI","hi/articles")):
    listing = gh(f"repos/{SPACE_REPO}/contents/{folder}")
    try:
        files = [f["name"] for f in json.loads(listing) if f["name"].endswith(".html")]
    except Exception:
        files = []
    for name in files:
        raw = subprocess.run(["curl","-sL",
            f"https://raw.githubusercontent.com/{SPACE_REPO}/main/{folder}/{name}"],
            capture_output=True, text=True).stdout
        if not raw: continue
        title, desc, dt, img = meta(raw)
        if not dt:
            dt = remote_git_date(SPACE_REPO, f"{folder}/{name}")
        if not dt: continue
        slug = name[:-5]
        posts.append(dict(title=title, desc=desc[:180], date=dt.isoformat(), src=src,
                          url=f"https://space.anipix.me/{urlpart}/{slug}.html",
                          img=fix_space(img) if img else ""))

posts.sort(key=lambda x: x["date"], reverse=True)
json.dump(posts, open("_allposts.json","w"), ensure_ascii=False)
print(f"collected {len(posts)} posts")

posts=json.load(open("_allposts.json"))

def esc(s): return H.escape(s or "", quote=True)

cards=""
for p in posts:
    src=p["src"]
    cls="b" if src=="Blog" else ("h" if "HI" in src else "s")
    label={"Blog":"Blog","Space":"Space","Space HI":"Space · हिंदी"}[src]
    d=p["date"]
    from datetime import datetime
    pretty=datetime.strptime(d,"%Y-%m-%d").strftime("%-d %B %Y")
    thumb=(f'<div class="th"><img src="{esc(p["img"])}" alt="" loading="lazy" decoding="async"></div>'
           if p.get("img") else '<div class="th noimg"></div>')
    cards+=f'''<a class="pcard" data-src="{esc(src)}" data-date="{d}" href="{esc(p["url"])}">
{thumb}
<div class="pb"><span class="src {cls}">{esc(label)}</span>
<h3>{esc(p["title"])}</h3>
<p>{esc(p["desc"])}</p>
<time datetime="{d}">{pretty}</time></div></a>
'''

PAGE=f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>All posts — AniPix</title>
<meta name="description" content="Every article on AniPix: anime episode guides, wallpaper advice and space missions from the blog and Orbit, newest first.">
<link rel="canonical" href="https://anipix.me/all-posts.html">
<meta property="og:title" content="All posts — AniPix">
<meta property="og:description" content="Every article on AniPix, newest first.">
<meta property="og:url" content="https://anipix.me/all-posts.html">
<style>
:root{{--bg:#f6f8fc;--card:#fff;--card2:#f2f5fb;--stroke:#e4e9f2;--stroke2:#d3dbeb;
--text:#0f172a;--sub:#5a6785;--sub2:#8a94ab;--accent:#3b82f6;--accent2:#8b5cf6;
--grad:linear-gradient(135deg,#3b82f6,#8b5cf6);--shadow:0 1px 2px rgba(15,23,42,.04),0 8px 24px -12px rgba(15,23,42,.12);
--shadow-lg:0 24px 50px -22px rgba(15,23,42,.28);--r:16px;--maxw:1080px}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--text);font-family:"Inter",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;line-height:1.65;letter-spacing:-.011em;-webkit-font-smoothing:antialiased}}
img{{max-width:100%;display:block}}
a{{color:var(--accent);text-decoration:none}}
.wrap{{max-width:var(--maxw);margin:0 auto;padding:0 20px}}
nav{{position:sticky;top:0;z-index:50;background:rgba(246,248,252,.86);backdrop-filter:saturate(180%) blur(14px);border-bottom:1px solid var(--stroke)}}
nav .wrap{{display:flex;align-items:center;gap:18px;height:64px}}
.brand{{display:flex;align-items:center;gap:9px;font-weight:800;color:var(--text);font-size:17px;letter-spacing:-.02em}}
.brand .mark{{width:26px;height:26px;border-radius:8px;background:var(--grad);display:grid;place-items:center;color:#fff;font-size:13px;font-weight:800}}
nav .links{{display:flex;gap:20px;margin-left:auto;align-items:center}}
nav .links a{{color:var(--sub);font-size:14.5px;font-weight:500}}
nav .links a:hover{{color:var(--text)}}
nav .links a.cta{{background:var(--grad);color:#fff;padding:8px 15px;border-radius:10px;font-weight:650}}
.hero{{padding:52px 0 26px;text-align:center}}
.eyebrow{{font-size:12.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--accent);font-weight:750;margin:0 0 12px}}
h1{{font-size:clamp(30px,5vw,48px);line-height:1.1;letter-spacing:-.04em;margin:0 0 14px;font-weight:820}}
.lead{{max-width:62ch;margin:0 auto;color:var(--sub);font-size:17px}}
.filters{{display:flex;gap:8px;justify-content:center;flex-wrap:wrap;margin:26px 0 30px}}
.filters button{{font:inherit;font-size:14px;font-weight:650;padding:8px 16px;border-radius:999px;cursor:pointer;
border:1px solid var(--stroke);background:var(--card);color:var(--sub)}}
.filters button.on{{background:var(--grad);color:#fff;border-color:transparent}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:18px;padding-bottom:56px}}
.pcard{{background:var(--card);border:1px solid var(--stroke);border-radius:var(--r);overflow:hidden;
box-shadow:var(--shadow);display:flex;flex-direction:column;color:inherit;transition:transform .16s,box-shadow .16s}}
.pcard:hover{{transform:translateY(-2px);box-shadow:var(--shadow-lg)}}
.th{{aspect-ratio:16/9;overflow:hidden;background:var(--card2)}}
.th img{{width:100%;height:100%;object-fit:cover}}
.pb{{padding:14px 16px 16px;display:flex;flex-direction:column;gap:8px;flex:1}}
.src{{align-self:flex-start;font-size:11px;font-weight:750;letter-spacing:.05em;text-transform:uppercase;
padding:3px 9px;border-radius:999px;border:1px solid var(--stroke);background:var(--card2);color:var(--sub)}}
.src.b{{color:#1d4ed8;border-color:#c7d7fb;background:#eef3fe}}
.src.s{{color:#7c3aed;border-color:#ddd0fb;background:#f4effe}}
.src.h{{color:#b45309;border-color:#f4dcc0;background:#fdf3e7}}
.pcard h3{{margin:0;font-size:16.5px;line-height:1.34;letter-spacing:-.015em;font-weight:700;color:var(--text)}}
.pcard p{{margin:0;font-size:13.5px;line-height:1.58;color:var(--sub);display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}}
.pcard time{{margin-top:auto;font-size:12.5px;color:var(--sub2);padding-top:6px}}
.count{{text-align:center;color:var(--sub2);font-size:13.5px;margin:0 0 18px}}
footer{{background:var(--card);border-top:1px solid var(--stroke);padding:34px 0;margin-top:20px}}
footer .wrap{{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;font-size:14px;color:var(--sub)}}
@media(max-width:860px){{nav .links{{display:none}}}}
</style>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-8218995202136403"
     crossorigin="anonymous"></script>
</head>
<body>
<nav><div class="wrap">
<a class="brand" href="/index.html"><span class="mark">A</span> AniPix</a>
<div class="links">
<a href="/wallpapers.html">Wallpapers</a><a href="/guides.html">Guides</a>
<a href="/all-posts.html">All posts</a><a href="/blog/">Blog</a><a href="/about.html">About</a>
<a class="cta" href="https://anipix.itch.io/anipix">Get the app</a>
</div></div></nav>

<main class="wrap">
<div class="hero">
<p class="eyebrow">Archive</p>
<h1>Every post on AniPix</h1>
<p class="lead">Anime episode guides and wallpaper advice from the blog, plus space missions from Orbit &mdash; newest first.</p>
</div>
<div class="filters">
<button class="on" data-f="all">All {len(posts)}</button>
<button data-f="Blog">Blog</button>
<button data-f="Space">Space</button>
<button data-f="Space HI">Space · हिंदी</button>
</div>
<p class="count" id="count">{len(posts)} posts</p>
<div class="grid" id="grid">
{cards}</div>
</main>

<footer><div class="wrap">
<span>&copy; 2026 AniPix</span>
<span><a href="/privacy.html">Privacy</a> &middot; <a href="/terms.html">Terms</a> &middot; <a href="/contact.html">Contact</a></span>
</div></footer>

<script>
(function(){{
  var cards=[].slice.call(document.querySelectorAll('.pcard'));
  var btns=[].slice.call(document.querySelectorAll('.filters button'));
  var out=document.getElementById('count');
  function apply(f){{
    var n=0;
    cards.forEach(function(c){{
      var show = f==='all' || c.dataset.src===f;
      c.style.display = show ? '' : 'none';
      if(show) n++;
    }});
    out.textContent = n + (n===1 ? ' post' : ' posts');
    btns.forEach(function(b){{ b.classList.toggle('on', b.dataset.f===f); }});
  }}
  btns.forEach(function(b){{ b.addEventListener('click',function(){{ apply(b.dataset.f); }}); }});
}})();
</script>
</body>
</html>
'''
open("all-posts.html","w",encoding="utf-8").write(PAGE)
print("all-posts.html written:", len(PAGE)//1024, "KB |", len(posts), "cards")
