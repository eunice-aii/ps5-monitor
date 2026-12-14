# 測試分支用：看各通路資料結構（不會合併到 main）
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
def sec(name, f):
    print("=" * 12, name)
    try: f()
    except Exception as e: print(f"ERR {name}", e)
q = urllib.parse.quote
def momo():
    u, t = get("https://www.momoshop.com.tw/search/" + q("PS5 主機") + "?viewport=mobile")
    print("FINAL", u)
    for m in re.finditer(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', t, re.S):
        try: d = json.loads(m.group(1))
        except Exception as e: print("LDERR", e); continue
        items = d if isinstance(d, list) else d.get("@graph", [d])
        for it in items:
            if isinstance(it, dict) and it.get("@type") == "ItemList":
                el = it.get("itemListElement", [])
                print("ITEMLIST", len(el))
                for x in el[:3]: print("ITEM", json.dumps(x, ensure_ascii=False)[:700])
    i = t.find("goodsCode"); print("GOODSCODE", flat(t[max(0, i-200):i+800]) if i >= 0 else None)
    i = t.find("i_code="); print("ICODE", flat(t[max(0, i-300):i+300]) if i >= 0 else None)
def eslite():
    u, t = get("https://athena.eslite.com/api/v2/search?q=" + q("PS5 主機") + "&size=40&start=0", {**UA, "Accept": "application/json"})
    d = json.loads(t); h = d["hits"]
    print("HITKEYS", list(h)[:10], "FOUND", h.get("found"))
    hit = h.get("hit") or []
    if hit:
        print("H0KEYS", list(hit[0])); f = hit[0].get("fields", hit[0]); print("F0KEYS", list(f)[:80])
        for x in hit[:6]:
            f = x.get("fields", x)
            print("ROW", {k: f.get(k) for k in ["name", "final_price", "mprice", "status", "stock", "url", "is_sold_out", "product_type", "pre_order", "sale_status"]})
def costco():
    u, t = get("https://www.costco.com.tw/rest/v2/taiwan/products/search?query=" + q("PS5") + "&fields=FULL&pageSize=50&lang=zh_TW&curr=TWD", {**UA, "Accept": "application/json"})
    d = json.loads(t); ps = d.get("products", [])
    print("N", len(ps), "P0KEYS", list(ps[0]) if ps else None)
    for p in ps:
        if "主機" in (p.get("name") or ""):
            print("ROW", p.get("name"), p.get("code"), (p.get("price") or {}).get("value"), json.dumps(p.get("stock"), ensure_ascii=False), p.get("url"), p.get("purchasable"))
def baha():
    u, t = get("https://buy.gamer.com.tw/search.php?kw=" + q("PS5 主機"))
    f = flat(t)
    i = f.find("主機"); print("BLK", f[max(0, i-1500):i+1200])
def etmall():
    u, t = get("https://www.etmall.com.tw/Search?keyword=" + q("PS5 主機"))
    f = flat(t)
    for pat in [r'https?://[a-z.]*etmall\.com\.tw/[^"\' ]*[Aa]pi[^"\' ]{0,80}', r'"/[A-Za-z/]*Search[A-Za-z/]*"', r'[A-Za-z]*Search[A-Za-z]*Url[^,]{0,120}']:
        print("PAT", pat, list(dict.fromkeys(re.findall(pat, f)))[:12])
    for kw in ["\"Title\"", "ProductName", "\"Name\"", "FinalPrice", "SalePrice", "GoodsName", "PS5 Slim"]:
        i = f.find(kw); print("KW", kw, f[max(0, i-200):i+400] if i >= 0 else None)
def carrefour():
    u, t = get("https://online.carrefour.com.tw/zh/search/?q=" + q("PS5 主機"))
    f = flat(t)
    for m in list(re.finditer(r"(PlayStation|PS5)[^<]{0,60}主機", f))[:2]:
        print("BLK", f[max(0, m.start()-1500):m.start()+1500])
def biggo():
    u, t = get("https://biggo.com.tw/s/" + q("PS5 主機") + "/")
    f = flat(t)
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
    print("NEXT", bool(m), len(m.group(1)) if m else 0)
    for kw in ['"store"', '"shop"', '"price"', '"title"', '"nindex"', '"oid"', '"store_name"', '"shop_name"']:
        i = (m.group(1) if m else f).find(kw); s = (m.group(1) if m else f)
        print("KW", kw, s[max(0, i-300):i+500] if i >= 0 else None)
def buy123():
    u, t = get("https://www.buy123.com.tw/search?q=" + q("PS5"))
    f = flat(t); i = f.find("主機"); print("BLK", f[max(0, i-800):i+800] if i >= 0 else f[:500])
def alts():
    for u in ["https://www.tk3c.com/search.aspx?query=" + q("PS5"), "https://www.tk3c.com/search.aspx?q=" + q("PS5"),
              "https://www.tk3c.com/dic1.aspx?search=" + q("PS5"),
              "https://www.elifemall.com.tw/search?q=" + q("PS5"), "https://www.elifemall.com.tw/search/result?keyword=" + q("PS5"),
              "https://www.elifemall.com.tw/searchresult?keyword=" + q("PS5"),
              "https://www.rakuten.com.tw/search/PS5/",
              "https://www.senao.com.tw/search?q=" + q("PS5"),
              "https://online.senao.com.tw/api/Search/Result?keyword=" + q("PS5")]:
        try:
            fu, t = get(u); f = flat(t)
            n = len(re.findall(r"PS5", f)); title = re.search(r"<title>(.*?)</title>", f)
            print("ALT", u, "->", fu, "LEN", len(t), "PS5", n, "TITLE", title.group(1)[:60] if title else "")
            i = f.find("主機"); 
            if n and i >= 0: print("  SNIP", re.sub(r"<[^>]+>", " ", f[max(0, i-300):i+300])[:400])
        except Exception as e: print("ALT", u, "ERR", e)
for n, fn in [("momo", momo), ("eslite", eslite), ("costco", costco), ("baha", baha), ("etmall", etmall), ("carrefour", carrefour), ("biggo", biggo), ("buy123", buy123), ("alts", alts)]:
    sec(n, fn)
