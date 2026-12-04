import json, re, urllib.request
from html import unescape
from pathlib import Path
BASE="https://nieuwspaal.nl"
SITEMAP=BASE+"/wp-sitemap-posts-post-1.xml"
headers={"User-Agent":"Mozilla/5.0 Nieuwspaal-Meppel-monitor/1.0"}
def get(u):
    req=urllib.request.Request(u,headers=headers); return urllib.request.urlopen(req,timeout=30).read().decode("utf-8","ignore")
urls=[]
try:
    xml=get(SITEMAP); urls=re.findall(r'<loc>(https://nieuwspaal\.nl/[^<]+)</loc>',xml)
except Exception as e: print(e)
res=[]
for u in urls[-300:]:
    try:
        html=get(u)
        txt=re.sub('<[^>]+>',' ',html)
        if 'meppel' not in unescape(txt).lower(): continue
        m=re.search(r'<title>(.*?)</title>',html,re.I|re.S); title=unescape(re.sub(r'\s+',' ',m.group(1))).replace(' - Nieuwspaal','').strip() if m else u
        dm=re.search(r'<meta[^>]+property=["\']article:published_time["\'][^>]+content=["\']([^"\']+)',html,re.I)
        res.append({'title':title,'url':u,'date':dm.group(1)[:10] if dm else ''})
    except Exception as e: print('skip',u,e)
res.sort(key=lambda x:x['date'],reverse=True)
Path('results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding='utf-8')
