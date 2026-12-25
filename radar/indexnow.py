"""IndexNow (Bing, Yandex, Seznam… — ChatGPT search dùng chỉ mục Bing). User duyệt 26/12.
Gửi URL trong sitemap.xml 1 lần/ngày (lượt full 10:47 JST trong update.yml); giá đổi mỗi ngày nên trang thật sự thay đổi.
Lỗi mạng → in ra và bỏ qua, không làm hỏng deploy."""
import json
import re
import sys
import urllib.request
from pathlib import Path

HOST = "kaitoriprice.com"
KEY = "168c69fb5ad779881506b668421e9dda"
SITE = Path(__file__).resolve().parent.parent / "site"


def main() -> int:
    if not (SITE / f"{KEY}.txt").exists():
        print("indexnow: thiếu file key"); return 0
    urls = re.findall(r"<loc>([^<]+)</loc>", (SITE / "sitemap.xml").read_text(encoding="utf-8"))
    urls = [u.replace("&amp;", "&") for u in urls if "?" not in u][:10000]
    body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt", "urlList": urls}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print("indexnow:", r.status, len(urls), "URL")
    except Exception as exc:  # noqa: BLE001
        print("indexnow lỗi (bỏ qua):", exc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
