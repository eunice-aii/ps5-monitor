#!/usr/bin/env python3
"""
PS5 光碟版/數位版主機 監控程式（PChome 24h、Yahoo購物中心、momo、宏碁遊戲）
- 每隔 N 秒查一次，找到「光碟版主機、價格 <= 上限、目前可購買」就推播通知
- 只用 Python 標準函式庫，不用裝任何套件
- 通知管道：ntfy（手機 App 最簡單）、Telegram、Discord，填哪個就用哪個

用法：
    python3 ps5_monitor.py            # 持續監控
    python3 ps5_monitor.py --once     # 只查一次（測試用）
    python3 ps5_monitor.py --test-notify   # 送一則測試通知
"""

import json
import os
import re
import sys
import time
from html import unescape as html_unescape
import urllib.parse
import urllib.request
from datetime import datetime

# ====================== 設定區 ======================
MAX_PRICE = int(os.environ.get("MAX_PRICE", "22000"))
MIN_PRICE = 12000            # 低於這個價格一定是配件，不是主機
CHECK_INTERVAL = 60          # 幾秒查一次（建議 >= 60，別太頻繁）
KEYWORDS = ["PS5 光碟版", "PS5 數位版", "PS5 Slim 主機", "PlayStation 5 主機"]
INCLUDE_BUNDLES = True       # True = 主機+遊戲同捆組也算；False = 只要單機

# --- 通知（不用的留空字串）---
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "")              # 例如 "ps5-alert-你自己取個難猜的名字"，手機裝 ntfy App 訂閱同名 topic
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")      # 跟 @BotFather 申請
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")        # 跟 @userinfobot 查
DISCORD_WEBHOOK = os.environ.get("DISCORD_WEBHOOK", "")         # Discord 頻道 → 整合 → Webhook

STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ps5_state.json")
# ===================================================

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/130.0 Safari/537.36"}

# 名稱一定要像「主機」
MUST_ANY = ["主機", "CFI-2", "Slim"]
# 排除：Pro、單賣的周邊配件、二手
# （只放「出現就代表這件商品本身是配件」的字，避免把「主機 + 手把組」「同捆包」「1TB SSD」這種主機誤排掉）
EXCLUDE = ["Pro", "PRO", "保護貼", "保護套", "保護殼", "收納", "包膜", "貼紙", "貼膜",
           "充電座", "充電器", "控制器 單", "支架", "直立架", "適用", "散熱", "外接", "擴充",
           "二手", "福利品", "Portal", "VR2", "外殼", "面板", "防塵"]
# 連續幾輪抓不到某家（出錯或一筆都對不到）就推播提醒，恢復時再推播一次
HEALTH_ALERT_ROUNDS = 30
BUNDLE_HINT = ["+", "＋", "同捆", "組", "《", "{"]


def log(msg):
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}", flush=True)


def http_get_json(url, timeout=15):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode("utf-8", errors="replace")
    # PChome 部分 API 回傳 JSONP 格式，去掉外層
    m = re.match(r"^[^\[{]*?\((.*)\)\s*;?\s*$", raw, re.S)
    return json.loads(m.group(1) if m else raw)


def http_post(url, data: dict, as_json=False, timeout=15):
    if as_json:
        body = json.dumps(data).encode()
        headers = {**UA, "Content-Type": "application/json"}
    else:
        body = urllib.parse.urlencode(data).encode()
        headers = UA
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


# ---------------- PChome ----------------
def pchome_search(keyword, pages=2):
    # 2026-12-14 起 PChome 停用 v3.3，改用 v4.3（欄位改成大寫開頭：Prods、Name、Price、TotalPage）
    prods = []
    for p in range(1, pages + 1):
        q = urllib.parse.quote(keyword)
        url = f"https://ecshweb.pchome.com.tw/search/v4.3/all/results?q={q}&page={p}&pageCount=40"
        data = http_get_json(url)
        if not isinstance(data, dict):
            raise ValueError("PChome 回傳格式不符（搜尋 API 可能又改了）")
        for x in data.get("Prods") or data.get("prods") or []:
            prods.append({"Id": x.get("Id"),
                          "name": x.get("Name") or x.get("name") or "",
                          "price": x.get("Price") or x.get("price") or 0})
        if p >= (data.get("TotalPage") or data.get("totalPage") or 1):
            break
        time.sleep(1)
    return prods


def pchome_buyable(ids):
    """回傳 {商品Id: (是否可購買, 即時價格)}。查不到狀態時視為未知(None)。"""
    result = {}
    for i in range(0, len(ids), 20):
        chunk = ids[i:i + 20]
        url = ("https://ecapi-cdn.pchome.com.tw/ecshop/prodapi/v2/prod/button"
               f"&id={','.join(chunk)}&fields=Id,Price,ButtonType,SaleStatus,Qty")
        try:
            data = http_get_json(url)
        except Exception as e:
            log(f"庫存 API 失敗：{e}")
            continue
        for item in data if isinstance(data, list) else []:
            pid = re.sub(r"-\d{3}$", "", item.get("Id", ""))  # 去掉規格尾碼 -000
            btn = item.get("ButtonType", "")
            price = (item.get("Price") or {}).get("P") or (item.get("Price") or {}).get("M")
            result[pid] = (btn == "ForSale", price)
    return result


def is_target(name):
    if not any(k in name for k in MUST_ANY):
        return False
    if not ("光碟" in name or "數位" in name or re.search(r"CFI-2\d{3}[AB]", name)):
        return False
    if "光碟機" in name and ("專用" in name or "主機" not in name):   # 單賣的外接光碟機
        return False
    if any(k in name for k in EXCLUDE):
        return False
    if not INCLUDE_BUNDLES and any(k in name for k in BUNDLE_HINT):
        return False
    return True


def check_pchome():
    seen = {}
    for kw in KEYWORDS:
        try:
            for p in pchome_search(kw):
                if p.get("Id") and is_target(p.get("name", "")):
                    seen[p["Id"]] = p
        except Exception as e:
            log(f"PChome 搜尋「{kw}」失敗：{e}")
        time.sleep(1)

    candidates = {pid: p for pid, p in seen.items() if int(p.get("price") or 0) <= MAX_PRICE + 3000}
    status = pchome_buyable(list(candidates))
    if candidates:
        log(f"PChome：價格範圍內 {len(candidates)} 筆，查到庫存狀態 {len(status)} 筆")

    hits = []
    for pid, p in candidates.items():
        ok, live_price = status.get(pid, (None, None))
        price = int(live_price or p.get("price") or 0)
        if ok and MIN_PRICE <= price <= MAX_PRICE:
            hits.append({
                "store": "PChome",
                "id": pid,
                "name": p["name"],
                "price": price,
                "url": f"https://24h.pchome.com.tw/prod/{pid}",
            })
    log(f"PChome：符合名稱 {len(seen)} 筆，可購買且 ≤ {MAX_PRICE} 共 {len(hits)} 筆")
    return hits, len(seen)


# ---------------- Yahoo購物中心 ----------------
def yahoo_search(keyword):
    q = urllib.parse.quote(keyword)
    req = urllib.request.Request(f"https://tw.buy.yahoo.com/search/product?p={q}&sort=rel",
                                 headers={**UA, "Accept-Language": "zh-TW,zh;q=0.9"})
    with urllib.request.urlopen(req, timeout=20) as r:
        page = r.read().decode("utf-8", errors="replace")
    i = page.find('"ecsearch":{"hits":')
    if i < 0:
        raise ValueError("找不到商品資料（Yahoo 頁面格式可能改了）")
    hits, _ = json.JSONDecoder().raw_decode(page, i + len('"ecsearch":{"hits":'))
    return hits


def check_yahoo():
    seen = {}
    for kw in KEYWORDS:
        try:
            for h in yahoo_search(kw):
                name = h.get("ec_title", "")
                if h.get("ec_productid") and is_target(name):
                    seen[h["ec_productid"]] = h
        except Exception as e:
            log(f"Yahoo 搜尋「{kw}」失敗：{e}")
        time.sleep(1)
    hits = []
    for pid, h in seen.items():
        price = int(float(h.get("ec_price") or 0))
        # 有些商品沒有 ec_stockcount 欄位：只要 ec_has_stock 是 1 就當有貨
        count = h.get("ec_stockcount")
        in_stock = h.get("ec_has_stock") == "1" and (count in (None, "") or int(count) > 0)
        if in_stock and MIN_PRICE <= price <= MAX_PRICE:
            hits.append({"store": "Yahoo", "id": pid, "name": h.get("ec_title", ""), "price": price,
                         "url": h.get("ec_item_url") or f"https://tw.buy.yahoo.com/gdsale/gdsale.asp?gdid={pid}"})
    log(f"Yahoo：符合名稱 {len(seen)} 筆，可購買且 ≤ {MAX_PRICE} 共 {len(hits)} 筆")
    return hits, len(seen)


# ---------------- momo購物網 ----------------
# ⚠ momo 的搜尋 API 欄位是依公開資料寫的，第一次請用 probe workflow 跑 --once 看紀錄確認
def momo_search(keyword):
    body = {"host": "momoshop", "flag": "searchEngine",
            "data": {"searchValue": keyword, "curPage": "1", "maxPage": "1", "searchType": "1",
                     "cateLevel": "-1", "cateCode": "-1", "priceS": "0", "priceE": "9999999"}}
    req = urllib.request.Request("https://apisearch.momoshop.com.tw/momoSearchCloud/moec/textSearch",
                                 data=json.dumps(body).encode(),
                                 headers={**UA, "Content-Type": "application/json",
                                          "Origin": "https://www.momoshop.com.tw",
                                          "Referer": "https://www.momoshop.com.tw/"},
                                 method="POST")
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.loads(r.read().decode("utf-8", errors="replace"))
    goods = ((data.get("rtnSearchData") or {}).get("goodsInfoList")) or []
    if not isinstance(goods, list):
        raise ValueError("momo 回傳格式不符")
    return goods


def _momo_price(g):
    raw = str(g.get("goodsPrice") or g.get("SALE_PRICE") or "")
    nums = re.findall(r"\d[\d,]*", raw)
    return int(nums[0].replace(",", "")) if nums else 0


def check_momo():
    seen = {}
    for kw in KEYWORDS:
        try:
            for g in momo_search(kw):
                code = str(g.get("goodsCode") or "")
                name = html_unescape(str(g.get("goodsName") or ""))
                if code and is_target(name):
                    seen[code] = g
        except Exception as e:
            log(f"momo 搜尋「{kw}」失敗：{e}")
        time.sleep(1)
    hits = []
    for code, g in seen.items():
        price = _momo_price(g)
        sold_out = str(g.get("goodsStock") or g.get("isSoldOut") or "").lower() in ("0", "y", "true", "soldout")
        if not sold_out and MIN_PRICE <= price <= MAX_PRICE:
            hits.append({"store": "momo", "id": code, "name": html_unescape(str(g.get("goodsName"))),
                         "price": price,
                         "url": f"https://www.momoshop.com.tw/goods/GoodsDetail.jsp?i_code={code}"})
    log(f"momo：符合名稱 {len(seen)} 筆，可購買且 ≤ {MAX_PRICE} 共 {len(hits)} 筆")
    return hits, len(seen)


# ---------------- 宏碁遊戲（PlayStation 台灣總代理）----------------
def _get_text(url, timeout=20):
    req = urllib.request.Request(url, headers={**UA, "Accept-Language": "zh-TW,zh;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="replace")


def check_acer():
    page = _get_text("https://www.acergaming.com/products/PS5")
    cards = re.split(r'class="productItem\b', page)[1:]
    seen = {}
    for c in cards:
        name = re.search(r'<h3 class="d-none">([^<]*)</h3>', c)
        link = re.search(r'href="(https://www\.acergaming\.com/product/detail/([^"?]+)[^"]*)"', c)
        price = re.search(r'data-price="([\d,]+)"', c)
        if not (name and link and price):
            continue
        n = html_unescape(name.group(1))
        if is_target(n):
            seen[link.group(2)] = {"name": n, "url": link.group(1), "price": int(price.group(1).replace(",", ""))}
    hits = []
    for pid, p in seen.items():
        if not (MIN_PRICE <= p["price"] <= MAX_PRICE):
            continue
        try:
            d = _get_text(p["url"])
        except Exception as e:
            log(f"宏碁 商品頁失敗 {pid}：{e}")
            continue
        m = re.search(r"availability:\s*'([a-z_ ]+)'", d)
        status = m.group(1) if m else ""
        if status and status != "out_of_stock":
            hits.append({"store": "宏碁遊戲", "id": pid, "name": p["name"], "price": p["price"], "url": p["url"]})
        time.sleep(1)
    log(f"宏碁遊戲：符合名稱 {len(seen)} 筆，可購買且 ≤ {MAX_PRICE} 共 {len(hits)} 筆")
    return hits, len(seen)


# ---------------- 通知 ----------------
def notify(title, body, url=None):
    sent = False
    if NTFY_TOPIC:
        try:
            payload = {"topic": NTFY_TOPIC, "title": title, "message": body,
                       "priority": 5, "tags": ["video_game"]}
            if url:
                payload["click"] = url
            http_post("https://ntfy.sh/", payload, as_json=True)
            sent = True
        except Exception as e:
            log(f"ntfy 失敗：{e}")
    if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID:
        try:
            http_post(f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
                      {"chat_id": TELEGRAM_CHAT_ID, "text": f"{title}\n{body}\n{url or ''}"})
            sent = True
        except Exception as e:
            log(f"Telegram 失敗：{e}")
    if DISCORD_WEBHOOK:
        try:
            http_post(DISCORD_WEBHOOK, {"content": f"**{title}**\n{body}\n{url or ''}"}, as_json=True)
            sent = True
        except Exception as e:
            log(f"Discord 失敗：{e}")
    if not sent:
        log("⚠ 沒有設定任何通知管道，只印在畫面上")
    print(f"\a🔔 {title}\n{body}\n{url or ''}", flush=True)


# ---------------- 狀態（避免重複通知）----------------
def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


CHECKERS = {"PChome": "check_pchome", "Yahoo": "check_yahoo", "momo": "check_momo", "宏碁遊戲": "check_acer"}
health = {}   # 店名 -> 連續失敗輪數（只存在記憶體，每輪 Actions 重新計算）


def track_health(store, ok):
    """連續 HEALTH_ALERT_ROUNDS 輪抓不到就推播一次；恢復時再推播一次。"""
    n = 0 if ok else health.get(store, 0) + 1
    if not ok and n == HEALTH_ALERT_ROUNDS:
        notify(f"⚠ PS5 監控：{store} 抓不到了",
               f"已連續 {n} 輪讀不到 {store} 的 PS5 商品，可能網站改版或擋連線，這段時間它的補貨不會通知你。")
    if ok and health.get(store, 0) >= HEALTH_ALERT_ROUNDS:
        notify(f"PS5 監控：{store} 恢復了", f"{store} 又讀得到了，繼續監控中。")
    health[store] = n


def run_once(state):
    hits = []
    ok_stores = set()
    for store, fn in CHECKERS.items():
        try:
            h, seen_count = globals()[fn]()
            hits += h
            ok = seen_count > 0          # 一筆都對不到，多半是網站格式改了或被擋
        except Exception as e:
            log(f"{fn} 錯誤：{e}")
            ok = False
        track_health(store, ok)
        if ok:
            ok_stores.add(store)
    now_ids = set()
    for h in hits:
        key = f"{h['store']}:{h['id']}"
        now_ids.add(key)
        prev = state.get(key)
        # 新上架/補貨 → 通知；價格比上次通知時更低 → 再通知
        if prev is None or h["price"] < prev:
            tag = "補貨/新上架" if prev is None else f"降價（{prev}→{h['price']}）"
            notify(f"PS5 可購買！${h['price']:,}",
                   f"[{h['store']}] {tag}\n{h['name']}", h["url"])
        state[key] = h["price"]
    # 已售完/下架的移出，下次補貨才會再通知
    # （這輪抓失敗的店不清，避免網站暫時連不上又回來時重複通知）
    for key in list(state):
        if key not in now_ids and key.split(":", 1)[0] in ok_stores:
            state.pop(key)
    save_state(state)


def main():
    if "--test-notify" in sys.argv:
        notify("PS5 監控測試", "收到這則代表通知設定 OK", "https://24h.pchome.com.tw/")
        return
    state = load_state()
    # --duration 秒數：跑這麼久就結束（給 GitHub Actions 用）
    duration = None
    if "--duration" in sys.argv:
        duration = int(sys.argv[sys.argv.index("--duration") + 1])
    start = time.time()
    log(f"開始監控：PS5 光碟版/數位版、≤ NT${MAX_PRICE:,}、每 {CHECK_INTERVAL} 秒（{'、'.join(CHECKERS)}）")
    while True:
        try:
            run_once(state)
        except Exception as e:
            log(f"本輪錯誤：{e}")
        if "--once" in sys.argv:
            break
        if duration and time.time() - start + CHECK_INTERVAL > duration:
            break
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
