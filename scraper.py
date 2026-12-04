import json
import re
import urllib.request
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
BASE = "https://nieuwspaal.nl"
HEADERS = {"User-Agent": "Mozilla/5.0 Nieuwspaal-Meppel-monitor/1.0"}
def get(url):
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", "ignore")
def locations(xml):
    return [unescape(url.strip()) for url in re.findall(r"<loc>(.*?)</loc>", xml, re.I | re.S)]
class ArticleParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_article = False
        self.depth = 0
        self.parts = []
    def handle_starttag(self, tag, attrs):
        if tag == "article" and not self.in_article:
            self.in_article = True
            self.depth = 1
        elif self.in_article:
            self.depth += 1
    def handle_startendtag(self, tag, attrs):
        pass
    def handle_endtag(self, tag):
        if self.in_article:
            self.depth -= 1
            if self.depth == 0:
                self.in_article = False
    def handle_data(self, data):
        if self.in_article:
            self.parts.append(data)
    @property
    def text(self):
        return " ".join(self.parts)
def metadata(page):
    title_match = re.search(r'<meta.*?["\']', page, re.I | re.S)
    if not title_match:
        title_match = re.search(r"<title>(.*?)</title>", page, re.I | re.S)
    title = unescape(re.sub(r"\s+", " ", title_match.group(1))).replace(" - Nieuwspaal", "").strip() if title_match else ""
    date_match = re.search(r'<meta[^"\']+', page, re.I)
    date = date_match.group(1)[:10] if date_match else ""
    return title, date
sitemap_index = get(BASE + "/wp-sitemap.xml")
sitemaps = [url for url in locations(sitemap_index) if "wp-sitemap-posts-post-" in url]
urls = []
for sitemap in sitemaps:
    urls.extend(locations(get(sitemap)))
results = []
for url in dict.fromkeys(urls):
    try:
        page = get(url)
        title, date = metadata(page)
        parser = ArticleParser()
        parser.feed(page)
        article_text = unescape(re.sub(r"\s+", " ", parser.text)).strip()
        if re.search(r"\bMeppel\b", title + " " + article_text, re.I):
            results.append({"title": title, "url": url, "date": date})
    except Exception as error:
        print("Overgeslagen:", url, error)
results.sort(key=lambda item: (item["date"], item["title"]), reverse=True)
Path("results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"{len(results)} artikelen over Meppel gevonden.")
