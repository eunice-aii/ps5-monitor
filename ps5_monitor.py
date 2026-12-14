# 測試分支用：逐家試各通路從 GitHub Actions 讀不讀得到（不會合併到 main）
import urllib.request, urllib.parse, json, re, gzip, http.cookiejar
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
      "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json;q=0.8,*/*;q=0.7"}
MUA = {**UA, "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"}
k = urllib.parse.quote("PS5")
k2 = urllib.parse.quote("PS5 主機")
T = [
 ("momo-m", f"https://m.momoshop.com.tw/search.momo?searchKeyword={k}", MUA, None),
 ("momo-www", f"https://www.momoshop.com.tw/search/searchShop.jsp?keyword={k}", UA, None),
 ("momo-api", "https://apisearch.momoshop.com.tw/momoSearchCloud/moec/textSearch", UA,
   {"host": "momoshop", "flag": "searchEngine", "data": {"searchValue": "PS5", "curPage": "1", "maxPage": "1", "searchType": "1", "cateLevel": "-1", "cateCode": "-1", "priceS": "0", "priceE": "9999999"}}),
 ("shopee", f"https://shopee.tw/api/v4/search/search_items?by=relevancy&keyword={k}&limit=30&newest=0&order=desc&page_type=search&scenario=PAGE_GLOBAL_SEARCH&version=2", UA, None),
 ("books", f"https://search.books.com.tw/search/query/key/{k2}/cat/all", UA, None),
 ("tkec", f"https://www.tkec.com.tw/search?q={k}", UA, None),
 ("tkec2", f"https://www.tkec.com.tw/Search?keyword={k}", UA, None),
 ("elifemall", f"https://www.elifemall.com.tw/search?keyword={k}", UA, None),
 ("etmall", f"https://www.etmall.com.tw/Search?keyword={k}", UA, None),
 ("friday", f"https://shopping.friday.tw/ec2/search?keyword={k}", UA, None),
 ("carrefour", f"https://online.carrefour.com.tw/zh/search/?q={k}", UA, None),
 ("costco-api", f"https://www.costco.com.tw/rest/v2/taiwan/products/search?query={k}&fields=FULL&pageSize=50&lang=zh_TW&curr=TWD", {**UA, "Accept": "application/json"}, None),
 ("costco", f"https://www.costco.com.tw/search?text={k}", UA, None),
 ("sony", f"https://store.sony.com.tw/search?q={k}", UA, None),
 ("eslite", f"https://www.eslite.com/search?query={k}", UA, None),
 ("eslite-api", f"https://athena.eslite.com/api/v2/search?q={k}&size=40&start=0", {**UA, "Accept": "application/json"}, None),
 ("yahoo-mall", f"https://tw.mall.yahoo.com/search/product?p={k2}", UA, None),
 ("coupang", f"https://www.tw.coupang.com/search?q={k2}", UA, None),
 ("rakuten", f"https://www.rakuten.com.tw/search/{k2}/", UA, None),
 ("buy123", f"https://www.buy123.com.tw/search?q={k}", UA, None),
 ("gamania-bh", f"https://buy.gamer.com.tw/search.php?kw={k}", UA, None),
 ("senao", f"https://online.senao.com.tw/Search/Result?keyword={k}", UA, None),
 ("biggo", f"https://biggo.com.tw/s/{k2}/", UA, None),
]
cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
def fetch(u, h, body):
    data = json.dumps(body).encode() if body else None
    hh = dict(h)
    if body: hh["Content-Type"] = "application/json"
    r = op.open(urllib.request.Request(u, data=data, headers=hh, method="POST" if body else "GET"), timeout=25)
    raw = r.read()
    if r.headers.get("Content-Encoding") == "gzip": raw = gzip.decompress(raw)
    return r.status, r.headers.get("Content-Type"), r.geturl(), raw.decode("utf-8", "replace")
for name, u, h, body in T:
    print("=" * 10, name, u)
    try:
        st, ct, final, t = fetch(u, h, body)
        flat = re.sub(r"\s+", " ", t)
        n = len(re.findall(r"PS5|PlayStation", flat, re.I))
        print(f"RES {name} STATUS {st} CT {ct} LEN {len(t)} PS5 {n} FINAL {final}")
        if t.lstrip()[:1] in "[{":
            try:
                d = json.loads(t); print(f"JSON {name}", list(d)[:20] if isinstance(d, dict) else f"list{len(d)}")
            except Exception: pass
        title = re.search(r"<title>(.*?)</title>", flat)
        print(f"TITLE {name}", title.group(1)[:120] if title else "")
        shown = 0
        for m in re.finditer(r"(PS5|PlayStation\s*5)", flat):
            seg = re.sub(r"<[^>]+>", " ", flat[max(0, m.start() - 120): m.start() + 220])
            seg = re.sub(r"\s+", " ", seg)
            if re.search(r"主機|光碟|數位|Slim", seg):
                print(f"SNIP {name} ::", seg[:300]); shown += 1
            if shown >= 4: break
        if n == 0:
            print(f"HEAD {name}", flat[:400])
    except Exception as e:
        b = ""
        if hasattr(e, "read"):
            try: b = re.sub(r"\s+", " ", e.read().decode("utf-8", "replace"))[:200]
            except Exception: pass
        print(f"RES {name} ERR {e} {b}")
