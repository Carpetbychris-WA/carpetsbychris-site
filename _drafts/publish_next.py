"""Publish the next queued blog post.

Usage (from the repo root):  python3 _drafts/publish_next.py YYYY-MM-DD
Prints the list of files it changed. Safe to re-run: if a post was already
published on that date, it does nothing.
"""
import datetime, html, json, os, re, sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
date = datetime.date.fromisoformat(sys.argv[1])
long_date = f"{date:%B} {date.day}, {date.year}"
qpath = os.path.join(root, "_drafts", "queue.json")
queue = json.load(open(qpath))

if any(q["published"] == date.isoformat() for q in queue):
    print("ALREADY PUBLISHED TODAY"); sys.exit(0)
nxt = next((q for q in queue if not q["published"]), None)
if not nxt:
    print("QUEUE EMPTY"); sys.exit(0)

slug, BASE = nxt["slug"], "https://www.carpetsbychris.com"
changed = []

def rw(name, fn):
    path = os.path.join(root, name)
    old = open(path).read()
    new = fn(old)
    if new != old:
        open(path, "w").write(new); changed.append(name)

# 1. the post itself
draft = open(os.path.join(root, "_drafts", slug + ".html")).read()
post = (draft.replace("__PUBDATE_ISO__", date.isoformat()).replace("__PUBDATE_LONG__", long_date)
             .replace("__ROBOTS__", "index,follow,max-image-preview:large"))
open(os.path.join(root, slug + ".html"), "w").write(post); changed.append(slug + ".html")

# 2. blog index card (newest first)
e = lambda s: html.escape(s, quote=True)
card = (f'<a class="card" href="/{slug}" style="text-decoration:none;color:inherit"><img class="photo" src="{nxt["image"]}" '
        f'alt="{e(nxt["alt"])}" loading="lazy" style="aspect-ratio:16/10;object-fit:cover;margin-bottom:14px">'
        f'<h3>{e(nxt["title"])}</h3><p>{e(nxt["lead"])}</p><p style="margin-top:10px;font-weight:600">Read more &rarr;</p></a>')
rw("blog.html", lambda t: t if f'href="/{slug}"' in t else t.replace('<div class="grid">', '<div class="grid">' + card, 1))

# 3. sitemap
def sm(t):
    if f"/{slug}<" in t: return t
    line = f"  <url><loc>{BASE}/{slug}</loc><lastmod>{date.isoformat()}</lastmod><priority>0.8</priority></url>\n"
    t = re.sub(r"(<url><loc>https://www\.carpetsbychris\.com/blog</loc>)(<lastmod>[^<]*</lastmod>)?", rf"\1<lastmod>{date.isoformat()}</lastmod>", t)
    i = t.index("</urlset>")
    return t[:i] + line + t[i:]
rw("sitemap.xml", sm)

# 4. llms.txt (for AI assistants)
rw("llms.txt", lambda t: t if f"/{slug})" in t else t.replace("## Blog\n", f"## Blog\n- [{nxt['title']}]({BASE}/{slug})\n", 1))

nxt["published"] = date.isoformat()
json.dump(queue, open(qpath, "w"), indent=2); changed.append("_drafts/queue.json")
print("PUBLISHED", slug)
print("CHANGED", " ".join(changed))
left = [q["title"] for q in queue if not q["published"]]
print("REMAINING", len(left), ("| next: " + left[0]) if left else "")
