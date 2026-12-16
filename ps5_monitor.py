# 測試分支用：找家樂福「出貨店庫存」的檢查方式（不會合併到 main）
import urllib.request, urllib.parse, re, http.cookiejar
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept-Language": "zh-TW,zh;q=0.9"}
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def get(u, data=None, hdr=None):
    h = dict(UA); h.update(hdr or {})
    r = op.open(urllib.request.Request(u, data=data, headers=h), timeout=25); return r.geturl(), r.read().decode("utf-8", "replace")
base = "https://online.uni-prosperity.com.tw"
pu, pp = get(base + "/zh/ps5/4413113200201.html")
f = re.sub(r"\s+", " ", pp)
for k in ["StockValidate", "stock-validate", "storeId", "shipStore", "出貨店", "deliveryStore", "data-quantity", "ats", "orderable"]:
    for x in list(re.finditer(re.escape(k), f))[:3]:
        print("PG", k, "::", re.sub(r'(src|data-src)="[^"]*"', '', f[max(0, x.start()-250): x.start()+250]))
js = sorted(set(re.findall(r'<script[^>]+src="([^"]+\.js[^"]*)"', pp)))
print("JS", js)
for s in js:
    u = s if s.startswith("http") else base + s
    try:
        _, t = get(u)
    except Exception as e:
        print("JSERR", u, e); continue
    for k in ["stock-validate", "StockValidate", "ifavailable", "庫存", "Cart-AddProduct", "addToCartPDP"]:
        for x in list(re.finditer(re.escape(k), t))[:3]:
            print("JS", s.rsplit("/", 1)[-1], k, "::", re.sub(r"\s+", " ", t[max(0, x.start()-400): x.start()+600]))
