# 測試分支用：燦坤、神腦、家樂福、東森結構（不會合併到 main）
import urllib.request, urllib.parse, json, re, gzip, http.cookiejar
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
      "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json;q=0.8,*/*;q=0.7"}
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def get(u, h=UA):
    r = op.open(urllib.request.Request(u, headers=h), timeout=25)
    raw = r.read()
    if r.headers.get("Content-Encoding") == "gzip": raw = gzip.decompress(raw)
    return r.geturl(), raw.decode("utf-8", "replace")
def flat(t): return re.sub(r"\s+", " ", t)
q = urllib.parse.quote
def sec(name, fn):
    print("=" * 12, name)
    try: fn()
    except Exception as e: print(f"ERR {name}", e)
def tk():
    for kw in ["PS5", "PS5 主機", "PlayStation 5"]:
        u, t = get("https://www.tk3c.com/search.aspx?q=" + q(kw)); f = flat(t)
        m = re.search(r"productlist: \{ products: \[(.*?)\], page", f)
        print("TK", kw, "PRODLIST", (m.group(1)[:1500] if m else None))
        i = f.find("pro_name"); j = f.find("prodlist")
        for k in ["pro_name", "prod_name", "item_name", "price", "ProdID=", "pid="]:
            i = f.find(k); print("TKKW", k, f[max(0, i-400):i+600] if i >= 0 else None)
        break
def senao():
    u, t = get("https://www.senao.com.tw/search?q=" + q("PS5") + "&type=product"); f = flat(t)
    hs = list(dict.fromkeys(re.findall(r'href="/products/([^"?#]+)', f)))
    print("SENAO HANDLES", len(hs), hs[:12])
    for h in hs[:3]:
        try:
            fu, j = get("https://www.senao.com.tw/products/" + h + ".js", {**UA, "Accept": "application/json"})
            d = json.loads(j); print("SENAOJS", d.get("title"), d.get("price"), d.get("available"), [ (v.get("title"), v.get("price"), v.get("available")) for v in d.get("variants", [])][:3])
        except Exception as e: print("SENAOJS ERR", h, e)
def cf():
    for kw in ["PS5 主機", "PS5"]:
        u, t = get("https://online.carrefour.com.tw/zh/search/?q=" + q(kw) + "&sz=48"); f = flat(t)
        tiles = re.findall(r'<a class="gtm-product-alink"[^>]*?href="([^"]+)"[^>]*?data-pid="([^"]+)"[^>]*?data-price="([^"]+)"[^>]*?data-name="([^"]*)"[^>]*?data-ifavailable="([^"]*)"', f)
        print("CF", kw, len(tiles))
        for x in tiles[:40]:
            if "主機" in x[3] or "Slim" in x[3]: print("CFROW", x)
def et():
    u, t = get("https://www.etmall.com.tw/Search/Get?keyword=" + q("PS5 主機"), {**UA, "Accept": "application/json"})
    d = json.loads(t); r = d.get("SearchProductResult") or {}
    print("ETKEYS", list(r)[:30])
    for k, v in r.items():
        if isinstance(v, list) and v and isinstance(v[0], dict) and "title" in v[0]:
            print("ETLIST", k, len(v))
            for x in v:
                if "主機" in x["title"]: print("ETROW", x["id"], x["title"][:70], x["finalPrice"], x["haveStocks"], x["purchasable"], x["online"], x["pageLink"])
    print("ETPAGE", {k: r.get(k) for k in ["totalCount", "TotalCount", "pageCount", "PageCount", "total"]})
for n, fn in [("tk", tk), ("senao", senao), ("cf", cf), ("et", et)]:
    sec(n, fn)
