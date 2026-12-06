import urllib.request, re
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36","Accept-Language":"zh-TW,zh;q=0.9"}
for u in ["https://store.acer.com/zh-tw/marketplace-games-0042701"]:
    try:
        t=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=25).read().decode("utf-8","replace")
        d=re.sub(r"\s+"," ",t); print("AS len",len(d))
        for kw in ["有庫存","缺貨","售完","無庫存","out-of-stock","in-stock","InStock","OutOfStock","availability","NT$","加入購物車","tocart"]:
            for m in list(re.finditer(re.escape(kw),d))[:2]: print("AS",kw,"::",re.sub(r"<[^>]+>"," ",d[max(0,m.start()-150):m.start()+150]))
    except Exception as e: print("AS ERR",e)
