import os
import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

# 由 GitHub Secrets 讀取（唔好直接寫死喺公開 repo）
TG_TOKEN = os.environ["TG_TOKEN"]
TG_CHAT_ID = os.environ["TG_CHAT_ID"]

# FlyerTalk Premium Fare Deals RSS
RSS_URL = "https://www.flyertalk.com/forum/external.php?type=RSS2&forumids=740"

# 關鍵字設定（全部大楷，程式會自動轉大楷比對）
DEST_KEYWORDS = ["MEL", "SYD", "MELBOURNE", "SYDNEY", "AUSTRALIA"]
ASIA_KEYWORDS = [
    "HKG", "TYO", "NRT", "HND", "KIX", "TPE", "SIN", "BKK", "CGK", "KUL",
    "MNL", "ICN", "PVG", "PEK", "SGN", "HAN", "ASIA", "TOKYO", "HONG KONG",
    "BANGKOK", "JAKARTA", "TAIPEI", "SEOUL", "SINGAPORE"
]

# 檢查過去幾多分鐘內嘅新帖（配合每 15 分鐘行一次，設 20 分鐘防漏）
LOOKBACK_MINUTES = 20

def send_telegram(message):
    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
    requests.post(url, data={
        "chat_id": TG_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": False
    }, timeout=10)

def check_deals():
    headers = {"User-Agent": "Mozilla/5.0"}
    resp = requests.get(RSS_URL, headers=headers, timeout=15)
    resp.raise_for_status()

    root = ET.fromstring(resp.content)
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(minutes=LOOKBACK_MINUTES)

    for item in root.findall("./channel/item"):
        title = item.findtext("title", "")
        link = item.findtext("link", "")
        pub_date_str = item.findtext("pubDate", "")

        if not pub_date_str:
            continue

        pub_date = parsedate_to_datetime(pub_date_str)
        if pub_date < cutoff:
            continue

        title_upper = title.upper()
        has_dest = any(k in title_upper for k in DEST_KEYWORDS)
        has_asia = any(k in title_upper for k in ASIA_KEYWORDS)

        # 如果想只要係飛澳洲就通知（唔限亞洲），將下面改做 if has_dest:
        if has_dest and has_asia:
            msg = f"🚨 <b>FlyerTalk 澳洲商務艙新帖</b>\n\n{title}\n\n🔗 {link}"
            send_telegram(msg)

if __name__ == "__main__":
    check_deals()
    send_telegram("✅ 測試成功！機票監察正常運行中")
