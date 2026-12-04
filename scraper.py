import json
import re
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
BASE = "https://nieuwspaal.nl"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; Nieuwspaal-Meppel-monitor/1.0)"}
RESULTS_FILE = Path("results.json")
CHECKED_FILE = Path("checked.json")
CUTOFF = (datetime.now(timezone.utc) - timedelta(days=365)).date()
def get(url):
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", "ignore")
def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default
def locations(xml):
    return [unescape(value.strip()) for value in re.findall(r"<loc>(.*?)</loc>", xml, re.I | re.S)]
def sitemap_entries(xml):
    output = []
    for block in re.findall(r"<url>(.*?)</url>", xml, re.I | re.S):
        location = re.search(r"<loc>(.*?)</loc>", block, re.I | re.S)
        modified = re.search(r"<lastmod>(.*?)</lastmod>", block, re.I | re.S)
        if location:
            url = unescape(location.group(1).strip())
            date = modified.group(1)[:10] if modified else ""
            output.append((url, date))
    return output
class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_title = False
        self.main_depth = 0
        self.skip_depth = 0
        self.title_parts = []
        self.main_parts = []
        self.meta_title = ""
        self.meta_description = ""
        self.published = ""
    def handle_starttag(self, tag, attrs):
        values = {key.lower(): value or "" for key, value in attrs}
        if tag == "title":
            self.in_title = True
        if tag == "main":
            self.main_depth += 1
        if tag in {"script", "style", "nav", "header", "footer", "aside", "form", "svg", "noscript"}:
            self.skip_depth += 1
        if tag == "meta":
            key = (values.get("property") or values.get("name")).lower()
            content = unescape(values.get("content", "")).strip()
            if key == "og:title":
                self.meta_title = content
            elif key in {"description", "og:description"} and len(content) > len(self.meta_description):
                self.meta_description = content
            elif key == "article:published_time":
                self.published = content[:10]
    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "main" and self.main_depth:
            self.main_depth -= 1
        if tag in {"script", "style", "nav", "header", "footer", "aside", "form", "svg", "noscript"} and self.skip_depth:
            self.skip_depth -= 1
    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)
        if self.main_depth and not self.skip_depth:
            self.main_parts.append(data)
    def values(self):
        title = self.meta_title or " ".join(self.title_parts)
        title = re.sub(r"\s+", " ", unescape(title)).replace(" - Nieuwspaal", "").strip()
        description = re.sub(r"\s+", " ", unescape(self.meta_description)).strip()
        main_text = re.sub(r"\s+", " ", unescape(" ".join(self.main_parts))).strip()
        return title, description, main_text[:6000], self.published
def parse_date(value):
    try:
        return datetime.strptime(value[:10], "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None
results = {item["url"]: item for item in load_json(RESULTS_FILE, []) if item.get("url")}
checked = set(load_json(CHECKED_FILE, []))
sitemap_index = get(BASE + "/wp-sitemap.xml")
post_sitemaps = [url for url in locations(sitemap_index) if "wp-sitemap-posts-post-" in url]
candidates = []
for sitemap_url in post_sitemaps:
    try:
        for url, last_modified in sitemap_entries(get(sitemap_url)):
            modified_date = parse_date(last_modified)
            if url not in checked and (not modified_date or modified_date >= CUTOFF):
                candidates.append(url)
    except Exception as error:
        print("Sitemap overgeslagen:", sitemap_url, error)
candidates = list(dict.fromkeys(candidates))
for number, url in enumerate(candidates, start=1):
    try:
        page = get(url)
        parser = PageParser()
        parser.feed(page)
        title, description, main_text, published = parser.values()
        publication_date = parse_date(published)
        if publication_date and publication_date < CUTOFF:
            checked.add(url)
            continue
        searchable = f"{title} {description} {main_text}"
        if re.search(r"\bMeppel(?:er|ers|se)?\b", searchable, re.I):
            results[url] = {"title": title or url, "url": url, "date": published}
        checked.add(url)
        print(f"{number}/{len(candidates)} gecontroleerd: {url}")
        time.sleep(0.5)
    except Exception as error:
        print("Niet gecontroleerd, wordt later opnieuw geprobeerd:", url, error)
output = sorted(results.values(), key=lambda item: (item.get("date", ""), item.get("title", "")), reverse=True)
RESULTS_FILE.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
CHECKED_FILE.write_text(json.dumps(sorted(checked), ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Klaar: {len(output)} Meppel-artikelen in de resultaten.")
