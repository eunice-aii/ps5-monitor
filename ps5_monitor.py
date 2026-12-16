# 測試分支用：看家樂福那台主機的庫存標示（不會合併到 main）
import urllib.request, urllib.parse, json, re, http.cookiejar
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept-Language": "zh-TW,zh;q=0.9"}
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def get(u):
    r = op.open(urllib.request.Request(u, headers=UA), timeout=25); return r.geturl(), r.read().decode("utf-8", "replace")
def flat(t): return re.sub(r"\s+", " ", t)
for kw in ["PS5 主機", "PlayStation 5 主機"]:
    final, page = get("https://online.carrefour.com.tw/zh/search/?q=" + urllib.parse.quote(kw) + "&sz=48")
    f = flat(page)
    for m in re.finditer(r'<div class="hot-recommend-item[^"]*">', f):
        blk = f[m.start(): m.start() + 6000]
        end = blk.find('<div class="hot-recommend-item', 10)
        blk = blk[:end if end > 0 else 6000]
        name = re.search(r'data-name="([^"]*)"', blk)
        if name and ("數位" in name.group(1) or "光碟" in name.group(1)) and ("PS5" in name.group(1) or "PlayStation" in name.group(1)):
            print("KW", kw, "NAME", name.group(1))
            print("TILE ::", re.sub(r'(src|data-src)="[^"]*"', '', blk)[:4000])
            href = re.search(r'href="([^"]+\.html)"', blk)
            if href:
                origin = re.match(r"https?://[^/]+", final).group(0)
                pu, pp = get(origin + href.group(1)); pf = flat(pp)
                print("PURL", pu, len(pp))
                for mm in re.finditer(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', pp, re.S):
                    print("LD ::", flat(mm.group(1))[:1500])
                for k in ["售完", "缺貨", "補貨", "已售", "無庫存", "到貨通知", "貨到通知", "availability", "InStock", "OutOfStock", "add-to-cart", "加入購物車", "disabled", "ifavailable", "orderable", "ATS", "stock", "Stock"]:
                    hits = [pf[max(0, x.start()-200): x.start()+250] for x in re.finditer(re.escape(k), pf)][:2]
                    for h in hits: print("PK", k, "::", re.sub(r'(src|data-src)="[^"]*"', '', h))
            break
    break
