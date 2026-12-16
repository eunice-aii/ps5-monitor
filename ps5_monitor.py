# 測試分支用：看這台主機在不同出貨店的庫存（只讀；不會合併到 main）
import urllib.request, urllib.parse, re, json, http.cookiejar, time
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept-Language": "zh-TW,zh;q=0.9", "X-Requested-With": "XMLHttpRequest", "Accept": "application/json"}
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def get(u):
    r = op.open(urllib.request.Request(u, headers=UA), timeout=25); return r.read().decode("utf-8", "replace")
base = "https://online.uni-prosperity.com.tw/on/demandware.store/Sites-Uniprosperity-Site/default/"
pg = get("https://online.uni-prosperity.com.tw/zh/ps5/4413113200201.html")
for k in ["order-store-id", "storeName", "deliveryStore", "shipping-store"]:
    for x in list(re.finditer(re.escape(k), pg))[:2]:
        print("PG", k, "::", re.sub(r"\s+", " ", pg[max(0, x.start()-200): x.start()+300]))
res = {}
for sid in list(range(100, 131)) + [1, 2, 3, 5, 10, 50, 200, 201, 300, 1001]:
    try:
        d = json.loads(get(base + "Product-StockValidate?pid=4413113200201&sid=" + str(sid)))
        res[sid] = d.get("data", {}).get("stockAvailable")
    except Exception as e:
        res[sid] = "ERR " + str(e)[:60]
    time.sleep(0.3)
print("BYSID", json.dumps(res, ensure_ascii=False))
try:
    print("AREA", get(base + "Address-AreaList")[:1500].replace("\n", " "))
except Exception as e:
    print("AREAERR", e)
