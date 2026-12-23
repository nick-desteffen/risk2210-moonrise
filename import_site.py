#!/usr/bin/env python3
"""Copy page text, images and downloads from the live site into this Jekyll project.
Run from the repo root while the OLD site is still online."""
import pathlib, re, sys
from urllib.parse import urljoin, urlparse, unquote
import requests
from bs4 import BeautifulSoup
from markdownify import markdownify

BASE = sys.argv[1] if len(sys.argv) > 1 else "https://risk2210.net"
HOSTS = {urlparse(BASE).netloc, "risk2210.net", "www.risk2210.net"}
FILES = re.compile(r"\.(png|jpe?g|gif|svg|webp|zip|pdf|docx?|xlsx?|psd)$", re.I)
failed = []

def get(url):
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    return r

def localize(url, page_url):
    full = urljoin(page_url, url)
    p = urlparse(full)
    if p.netloc not in HOSTS:
        return url
    if not FILES.search(p.path):
        return p.path + ("#" + p.fragment if p.fragment else "")
    # drop the Rails asset fingerprint from the file name
    path = re.sub(r"-[0-9a-f]{32,64}(?=\.\w+$)", "", unquote(p.path))
    dest = pathlib.Path(path.lstrip("/"))
    if not dest.exists():
        try:
            data = get(full).content
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        except Exception as e:
            failed.append(f"{full}: {e}")
    return path.replace(" ", "%20")

def content(soup):
    for t in soup.select("script, style, .modal"):
        t.decompose()
    node = soup.find("h1")
    if node is None:
        raise ValueError("no <h1> found")
    while node.parent.name not in ("body", "html") and not node.parent.select("nav, .navbar"):
        node = node.parent
    node.find("h1").decompose()
    return node

pages = sorted(pathlib.Path("expansions").glob("*.md")) + [pathlib.Path("resources.md")]
for md in pages:
    front = re.match(r"---\n.*?\n---\n", md.read_text(), re.S).group(0)
    url = BASE + re.search(r"permalink: (\S+)", front).group(1)
    try:
        node = content(BeautifulSoup(get(url).text, "html.parser"))
        for tag, attr in (("a", "href"), ("img", "src")):
            for el in node.find_all(tag, **{attr: True}):
                el[attr] = localize(el[attr], url)
        body = markdownify(str(node), heading_style="ATX", bullets="-")
        body = re.sub(r"\n\s*\n\s*\n+", "\n\n", body).strip()
        md.write_text(f"{front}\n{body}\n", encoding="utf-8")
        print("ok  ", md, len(body))
    except Exception as e:
        failed.append(f"{url}: {e}")

# home page images
home = BeautifulSoup(get(BASE).text, "html.parser")
for img in home.find_all("img", src=True):
    localize(img["src"], BASE)

print("\n".join(["FAILED:"] + failed) if failed else "All pages and files imported.")
