# 測試分支用：找 PChome 新的搜尋 API（不會合併到 main）
import urllib.request, urllib.parse, json, re
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept-Language": "zh-TW,zh;q=0.9", "Accept": "application/json, text/plain, */*",
      "Referer": "https://24h.pchome.com.tw/"}
q = urllib.parse.quote("PS5 主機")
urls = [
 f"https://ecshweb.pchome.com.tw/search/v3.3/all/results?q={q}&page=1&sort=sale/dc",
 f"https://ecshweb.pchome.com.tw/search/v3.3/all/results?q={q}&page=1",
 f"https://ecshweb.pchome.com.tw/search/v4.3/all/results?q={q}&page=1&pageCount=40",
 f"https://ecshweb.pchome.com.tw/search/v4.3/all/results?q={q}&page=1",
 f"https://ecshweb.pchome.com.tw/search/v4.2/all/results?q={q}&page=1",
 f"https://ecshweb.pchome.com.tw/search/v4/all/results?q={q}&page=1",
 f"https://ecapi-cdn.pchome.com.tw/search/v4.3/all/results?q={q}&page=1",
 f"https://ecapi.pchome.com.tw/search/v4.3/all/results?q={q}&page=1",
 f"https://ecshweb.pchome.com.tw/search/v3.3/?q={q}",
 f"https://24h.pchome.com.tw/search/?q={q}",
]
def get(u):
    r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25)
    return r.status, r.headers.get("Content-Type"), r.geturl(), r.read().decode("utf-8", "replace")
for u in urls:
    print("=" * 20, u)
    try:
        st, ct, final, t = get(u)
        print("STATUS", st, ct, "FINAL", final, "LEN", len(t))
        print("HEAD", re.sub(r"\s+", " ", t[:700]))
        if "json" in (ct or "") or t.lstrip()[:1] in "[{":
            try:
                d = json.loads(t)
                if isinstance(d, dict):
                    print("KEYS", list(d)[:30])
                    for k, v in d.items():
                        if isinstance(v, list) and v and isinstance(v[0], dict):
                            print("LIST", k, len(v), "ITEMKEYS", list(v[0])[:40]); print("ITEM0", json.dumps(v[0], ensure_ascii=False)[:600])
                elif isinstance(d, list):
                    print("TOPLIST", len(d), json.dumps(d[:2], ensure_ascii=False)[:600])
            except Exception as e:
                print("JSONERR", e)
        else:
            for pat in [r"__NEXT_DATA__", r"ecshweb\.pchome\.com\.tw/search/[^\"'\s]{0,80}", r"search/v\d[\.\d]*[^\"'\s]{0,60}",
                        r"api[^\"'\s]{0,20}pchome[^\"'\s]{0,80}", r"DGB[A-Z0-9]{2,}-[A-Z0-9]{6,}"]:
                ms = list(dict.fromkeys(re.findall(pat, t)))[:8]
                print("PAT", pat, ms)
            m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
            if m:
                s = m.group(1)
                print("NEXTLEN", len(s))
                for kw in ["PS5", "prods", "Prods", "Id", "Price", "price", "name", "Name"]:
                    i = s.find(f'"{kw}"')
                    if i >= 0: print("NEXT", kw, "::", s[max(0, i - 200):i + 300])
    except Exception as e:
        body = ""
        if hasattr(e, "read"):
            try: body = e.read().decode("utf-8", "replace")[:300]
            except Exception: pass
        print("ERR", e, body)
