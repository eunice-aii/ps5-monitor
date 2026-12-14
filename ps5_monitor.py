# 測試分支用：看各通路資料結構 第二輪（不會合併到 main）
import urllib.request, urllib.parse, json, re, gzip, http.cookiejar
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
      "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json;q=0.8,*/*;q=0.7"}
MUA = {**UA, "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"}
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def get(u, h=UA):
    r = op.open(urllib.request.Request(u, headers=h), timeout=25)
    raw = r.read()
    if r.headers.get("Content-Encoding") == "gzip": raw = gzip.decompress(raw)
    return r.geturl(), raw.decode("utf-8", "replace")
def flat(t): return re.sub(r"\s+", " ", t)
q = urllib.parse.quote
def win(tag, f, pat, before=600, after=900, n=2):
    ms = list(re.finditer(pat, f))
    print(f"{tag} MATCHES {len(ms)}")
    for m in ms[:n]: print(f"{tag} WIN ::", f[max(0, m.start()-before): m.start()+after])
def sec(name, fn):
    print("=" * 12, name)
    try: fn()
    except Exception as e: print(f"ERR {name}", e)
def momo():
    u, t = get("https://m.momoshop.com.tw/search.momo?searchKeyword=" + q("PS5 主機"), MUA)
    print("FINAL", u, len(t))
    for m in re.finditer(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', t, re.S):
        try: d = json.loads(m.group(1))
        except Exception: continue
        for it in (d if isinstance(d, list) else d.get("@graph", [d])):
            if isinstance(it, dict) and it.get("@type") == "ItemList":
                el = it.get("itemListElement", []); print("ITEMLIST", len(el))
                for x in el[:3]: print("ITEM", json.dumps(x, ensure_ascii=False)[:900])
    f = flat(t); win("MOMO", f, r"i_code=|goodsCode", 300, 600, 2)
def baha():
    u, t = get("https://buy.gamer.com.tw/search.php?kw=" + q("PS5 主機")); f = flat(t)
    win("BAHA", f, r"NT\$", 1500, 300, 2)
def tk3c():
    u, t = get("https://www.tk3c.com/search.aspx?q=" + q("PS5 主機")); f = flat(t)
    win("TK", f, r"主機", 900, 900, 2)
def senao():
    for u in ["https://www.senao.com.tw/search/suggest.json?q=" + q("PS5") + "&resources[type]=product&resources[limit]=10",
              "https://www.senao.com.tw/search?q=" + q("PS5") + "&view=json", "https://www.senao.com.tw/products.json?limit=5"]:
        try:
            fu, t = get(u, {**UA, "Accept": "application/json"}); print("SENAO", u, "->", fu, len(t), flat(t)[:900])
        except Exception as e: print("SENAO", u, "ERR", e)
    u, t = get("https://www.senao.com.tw/search?q=" + q("PS5")); f = flat(t)
    win("SENAOH", f, r"PS5[^<]{0,40}主機", 800, 800, 2)
def carrefour():
    u, t = get("https://online.carrefour.com.tw/zh/search/?q=" + q("PS5")); f = flat(t)
    win("CF", f, r'class="[^"]*(product-tile|commodity-item|box-img|item-product)', 200, 1600, 2)
    win("CF2", f, r"PS5[^<]{0,50}(主機|Slim)", 1200, 900, 2)
def etmall():
    for u in ["https://m.etmall.com.tw/Search?keyword=" + q("PS5 主機"),
              "https://www.etmall.com.tw/Search/Get?keyword=" + q("PS5 主機"),
              "https://www.etmall.com.tw/Search/GetSearchResult?keyword=" + q("PS5 主機")]:
        try:
            fu, t = get(u); f = flat(t); print("ET", u, "->", fu, len(t), "PS5", f.count("PS5"))
            win("ETW", f, r"PS5[^<\"]{0,40}主機", 400, 600, 2)
        except Exception as e: print("ET", u, "ERR", e)
    u, t = get("https://www.etmall.com.tw/Resource/Bundle/Search.js")
    print("ETJS", len(t), list(dict.fromkeys(re.findall(r'["\'](/[A-Za-z]+/[A-Za-z/]*(?:Search|search|Product|Goods)[A-Za-z/]*)["\']', t)))[:30])
for n, fn in [("momo", momo), ("baha", baha), ("tk3c", tk3c), ("senao", senao), ("carrefour", carrefour), ("etmall", etmall)]:
    sec(n, fn)
