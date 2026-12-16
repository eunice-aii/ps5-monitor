# 測試分支用：呼叫家樂福 Product-StockValidate 看真正庫存（只讀，不加購物車；不會合併到 main）
import urllib.request, urllib.parse, re, http.cookiejar
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept-Language": "zh-TW,zh;q=0.9"}
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def get(u, hdr=None):
    h = dict(UA); h.update(hdr or {})
    r = op.open(urllib.request.Request(u, headers=h), timeout=25); return r.geturl(), r.read().decode("utf-8", "replace")
final, page = get("https://online.carrefour.com.tw/zh/search/?q=" + urllib.parse.quote("PS5 主機") + "&sz=48")
origin = re.match(r"https?://[^/]+", final).group(0)
sid = re.search(r'name="order-store-id"[^>]*value="([^"]*)"', page) or re.search(r'value="([^"]*)"[^>]*name="order-store-id"', page)
print("SID", sid.group(1) if sid else None)
pids = re.findall(r'class="gtm-product-alink"[^>]*?data-pid="([^"]+)"', page)
print("PIDS", len(pids), pids[:10])
q = urllib.parse.urlencode({"pid": ",".join(pids), "sid": sid.group(1) if sid else ""})
_, t = get(origin + "/on/demandware.store/Sites-Uniprosperity-Site/default/Product-StockValidate?" + q,
           {"X-Requested-With": "XMLHttpRequest", "Accept": "application/json"})
print("SV", t[:3000])
_, t2 = get(origin + "/on/demandware.store/Sites-Uniprosperity-Site/default/Product-StockValidate?pid=4413113200201&sid=" + (sid.group(1) if sid else ""),
            {"X-Requested-With": "XMLHttpRequest", "Accept": "application/json"})
print("SV1", t2[:1500])
# 看前端怎麼解讀回應
for s in re.findall(r'<script[^>]+src="([^"]*uni-funtional[^"]*)"', page):
    _, js = get(s if s.startswith("http") else origin + s)
    i = js.find("url-stock-validate")
    print("JSX", re.sub(r"\s+", " ", js[i: i + 3500]))
