import re, os, sys, json
from html.parser import HTMLParser
from urllib.parse import urlparse

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
html_files = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    if ".git" in dirpath:
        continue
    for f in filenames:
        if f.endswith(".html"):
            html_files.append(os.path.join(dirpath, f))

errors = []
warnings = []

def url_to_path(href, current_file):
    # strip fragment/query
    href_clean = href.split("#")[0].split("?")[0]
    if href_clean == "":
        return None  # just an anchor
    if href_clean.startswith("http://") or href_clean.startswith("https://"):
        p = urlparse(href_clean)
        if p.netloc not in ("masterscaper.com", "www.masterscaper.com"):
            return "EXTERNAL"
        href_clean = p.path
    if href_clean.startswith("/"):
        rel = href_clean.lstrip("/")
        path = os.path.join(ROOT, rel)
    else:
        path = os.path.normpath(os.path.join(os.path.dirname(current_file), href_clean))
    if path.endswith("/") or path == ROOT:
        path = os.path.join(path, "index.html")
    elif not os.path.splitext(path)[1]:
        # directory-style link without trailing slash
        candidate_idx = os.path.join(path, "index.html")
        if os.path.isdir(path):
            path = candidate_idx
    return path

class LinkParser(HTMLParser):
    def __init__(self, filename):
        super().__init__()
        self.filename = filename
        self.links = []
        self.imgs = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and "href" in attrs:
            self.links.append(attrs["href"])
        if tag == "img" and "src" in attrs:
            self.imgs.append((attrs["src"], attrs.get("alt")))
        if tag == "link" and attrs.get("rel") == "canonical":
            pass
        if tag == "script" and "src" in attrs:
            self.links.append(attrs["src"])

all_jsonld_errors = []
for fpath in sorted(html_files):
    content = open(fpath, encoding="utf-8").read()
    parser = LinkParser(fpath)
    parser.feed(content)
    for href in parser.links:
        if href.startswith("mailto:") or href.startswith("tel:") or href.startswith("javascript:"):
            continue
        result = url_to_path(href, fpath)
        if result is None or result == "EXTERNAL":
            continue
        if not os.path.exists(result):
            errors.append(f"BROKEN LINK in {fpath}: href='{href}' -> {result}")
    for src, alt in parser.imgs:
        if src.startswith("http://") or src.startswith("https://"):
            p = urlparse(src)
            allowed_domains = ("cdn.shopify.com", "hakkai.com", "cdn11.bigcommerce.com", "aquascapesupply.co")
            if not any(d in p.netloc for d in allowed_domains) and p.netloc not in ("masterscaper.com","www.masterscaper.com"):
                warnings.append(f"UNEXPECTED IMG DOMAIN in {fpath}: src='{src}'")
            if "cdn11.bigcommerce.com" in p.netloc:
                warnings.append(f"BIGCOMMERCE HOTLINK (404 risk post-cutover) in {fpath}: src='{src}'")
        else:
            result = url_to_path(src, fpath)
            if result and result != "EXTERNAL" and not os.path.exists(result):
                errors.append(f"BROKEN IMG SRC in {fpath}: src='{src}' -> {result}")
        if not alt or not alt.strip():
            warnings.append(f"MISSING/EMPTY ALT in {fpath}: src='{src}'")
    # JSON-LD validation
    for m in re.finditer(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', content, re.S):
        raw = m.group(1).strip()
        try:
            json.loads(raw)
        except Exception as e:
            all_jsonld_errors.append(f"{fpath}: JSON-LD parse error: {e}")

print("=== BROKEN LINKS/IMAGES ===")
if errors:
    for e in errors:
        print(e)
else:
    print("none")

print()
print("=== WARNINGS ===")
if warnings:
    for w in warnings:
        print(w)
else:
    print("none")

print()
print("=== JSON-LD ERRORS ===")
if all_jsonld_errors:
    for e in all_jsonld_errors:
        print(e)
else:
    print("none")

print()
print(f"Total HTML files checked: {len(html_files)}")
