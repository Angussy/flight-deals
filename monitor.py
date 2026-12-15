import os
import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

TG_TOKEN = os.environ["TG_TOKEN"]
TG_CHAT_ID = os.environ["TG_CHAT_ID"]

# 監察來源（FlyerTalk + Secret Flying + Travel-Dealz 商務艙）
FEEDS = [
    ("FlyerTalk", "https://www.flyertalk.com/forum/external.php?type=RSS2&forumids=740", False),
    ("Secret Flying", "https://www.secretflying.com/feed/", True),
    ("Travel-Dealz", "https://travel-dealz.com/category/flights/business-class/feed/", False),
]

DEST_KEYWORDS = ["MEL", "SYD", "MELBOURNE", "SYDNEY", "AUSTRALIA"]
ASIA_KEYWORDS = [
    "HKG", "TYO", "NRT", "HND", "KIX", "TPE", "SIN", "BKK", "CGK", "KUL",
    "MNL", "ICN", "PVG", "PEK", "SGN", "HAN", "ASIA", "TOKYO", "HONG KONG",
    "BANGKOK", "JAKARTA", "TAIPEI", "SEOUL", "SINGAPORE", "JAPAN", "CHINA"
]
CABIN_KEYWORDS = ["BUSINESS", "FIRST CLASS", "ERROR FARE", "MISTAKE", "BUG"]

LOOKBACK_MINUTES = 20

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
    "Accept": "application/rss+xml, application/xml, text/xml, */*",
    "Accept-Language": "en-US,en;q=0.9",
}

def send_telegram(message):
    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
    r = requests.post(url, data={
        "chat_id": TG_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": False
    }, timeout=10)
    print("Telegram 回覆:", r.status_code, r.text)
    r.raise_for_status()

def check_deals():
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(minutes=LOOKBACK_MINUTES)
    ok_sources = []

    for name, url, require_cabin_kw in FEEDS:
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            resp.raise_for_status()
            root = ET.fromstring(resp.content)
            ok_sources.append(name)

            for item in root.findall("./channel/item"):
                title = item.findtext("title", "")
                link = item.findtext("link", "")
                pub_date_str = item.findtext("pubDate", "")
                if not pub_date_str:
                    continue

                pub_date = parsedate_to_datetime(pub_date_str)
                if pub_date.tzinfo is None:
                    pub_date = pub_date.replace(tzinfo=timezone.utc)
                if pub_date < cutoff:
                    continue

                title_upper = title.upper()
                has_dest = any(k in title_upper for k in DEST_KEYWORDS)
                has_asia = any(k in title_upper for k in ASIA_KEYWORDS)
                has_cabin = (not require_cabin_kw) or any(k in title_upper for k in CABIN_KEYWORDS)

                if has_dest and has_asia and has_cabin:
                    msg = f"🚨 <b>[{name}] 澳洲商務艙新帖</b>\n\n{title}\n\n🔗 {link}"
                    send_telegram(msg)
        except Exception as e:
            print(f"{name} 讀取失敗: {e}")

    # 如果係你手動撳 Run workflow，就會發送一次測試成功通知
    if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":
        sources_txt = "、".join(ok_sources) if ok_sources else "無"
        send_telegram(f"✅ 測試成功！機票監察運行中。\n成功連線來源：{sources_txt}")

if __name__ == "__main__":
    check_deals()
