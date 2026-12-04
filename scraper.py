import json
import re
import urllib.request
from datetime import datetime, timedelta, timezone
from html import unescape
from pathlib import Path
BASE = "https://nieuwspaal.nl"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; Nieuwspaal-Meppel-monitor/1.0)"}
RESULTS_FILE = Path("results.json")
CHECKED_FILE = Path("checked.json")
CUTOFF = (datetime.now(timezone.utc) - timedelta(days=365)).date()
INITIAL_RESULTS = [
    {"title": "Geduld is op: Gemeente gaat bladeren handmatig van bomen plukken", "url": "https://nieuwspaal.nl/geduld-is-op-gemeente-gaat-bladeren-handmatig-van-bomen-plukken/", "date": "2026-11-08"},
    {"title": "Meppel laat gezichten van wethouders uithakken in de Havelterberg", "url": "https://nieuwspaal.nl/meppel-laat-gezichten-van-wethouders-uithakken-in-de-havelterberg/", "date": "2026-09-04"},
    {"title": "Buurtwacht Meppel-Noord vordert opblaaszwembadjes als noodwaterberging", "url": "https://nieuwspaal.nl/buurtwacht-meppel-noord-vordert-opblaaszwembadjes-als-noodwaterberging/", "date": "2026-08-26"},
    {"title": "Rioolwaterzuivering Meppel nu ook wellness resort", "url": "https://nieuwspaal.nl/rioolwaterzuivering-meppel-nu-ook-wellness-resort/", "date": "2026-06-05"},
    {"title": "Meppel komt met voordelig onbeperkt stoepabonnement", "url": "https://nieuwspaal.nl/meppel-komt-met-voordelig-onbeperkt-stoepabonnement/", "date": "2026-06-03"},
    {"title": "Buurtwacht Meppel ontwikkelt eigen straaljager", "url": "https://nieuwspaal.nl/buurtwacht-meppel-ontwikkelt-eigen-straaljager/", "date": "2026-02-27"},
    {"title": "Gemeente Meppel opent eerste Drentse datacenter", "url": "https://nieuwspaal.nl/gemeente-meppel-opent-eerste-drentse-datacenter/", "date": "2026-01-25"}
]
def get(url):
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", "ignore")
def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default
def extract_locations(xml):
    return [unescape(value.strip()) for value in re.findall(r"<loc>(.*?)</loc>", xml, re.I | re.S)]
def extract_entries(xml):
    entries = []
    for block in re.findall(r"<url>(.*?)</url>", xml, re.I | re.S):
        location = re.search(r"<loc>(.*?)</loc>", block, re.I | re.S)
        modified = re.search(r"<lastmod>(.*?)</lastmod>", block, re.I | re.S)
        if location:
            url = unescape(location.group(1).strip())
            date = modified.group(1)[:10] if modified else ""
            entries.append((url, date))
    return entries
def extract_meta(html, name):
    patterns = [
        rf'<meta[^>]+(?:property|name)=["\']{re.escape(name)}["\'][^>]+content=["\'](.*?)["\']',
     
    ]
    for pattern in patterns:
        match = re.search(pattern, html, re.I | re.S)
        if match:
            return unescape(re.sub(r"\s+", " ", match.group(1))).strip()
    return ""
def extract_article_data(html):
    title = extract_meta(html, "og:title")
    description = extract_meta(html, "og:description") or extract_meta(html, "description")
    published = extract_meta(html, "article:published_time")[:10]
    structured_text = " ".join(re.findall(r'"(?:headline|description|articleBody)"\s*:\s*"(.*?)"', html, re.I | re.S))
    structured_text = unescape(structured_text.replace("\\n", " ").replace('\\"', '"'))
    searchable = re.sub(r"\s+", " ", f"{title} {description} {structured_text}")
    return title.replace(" - Nieuwspaal", "").strip(), published, searchable
def parse_date(value):
    try:
        return datetime.strptime(value[:10], "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None
results = {item["url"]: item for item in INITIAL_RESULTS}
for item in load_json(RESULTS_FILE, []):
    if item.get("url"):
        results[item["url"]] = item
checked = set(load_json(CHECKED_FILE, []))
checked.update(results.keys())
index = get(BASE + "/wp-sitemap.xml")
sitemaps = [url for url in extract_locations(index) if "wp-sitemap-posts-post-" in url]
candidates = []
for sitemap_url in sitemaps:
    try:
        for url, modified in extract_entries(get(sitemap_url)):
            modified_date = parse_date(modified)
            if url not in checked and (not modified_date or modified_date >= CUTOFF):
                candidates.append(url)
    except Exception as error:
        print("Sitemap overgeslagen:", sitemap_url, error)
candidates = list(dict.fromkeys(candidates))
for number, url in enumerate(candidates, start=1):
    try:
        html = get(url)
        title, published, searchable = extract_article_data(html)
        published_date = parse_date(published)
        if not published_date or published_date >= CUTOFF:
            if re.search(r"\bMeppel(?:er|ers|se)?\b", searchable, re.I):
                results[url] = {"title": title or url, "url": url, "date": published}
        checked.add(url)
        print(f"{number}/{len(candidates)} gecontroleerd")
    except Exception as error:
        print("Wordt later opnieuw geprobeerd:", url, error)
output = sorted(results.values(), key=lambda item: (item.get("date", ""), item.get("title", "")), reverse=True)
RESULTS_FILE.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
CHECKED_FILE.write_text(json.dumps(sorted(checked), ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Klaar: {len(output)} Meppel-artikelen in de resultaten.")
