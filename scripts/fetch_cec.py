#!/usr/bin/env python3
"""從中選會開票網站抓取 22 縣市長得票數，輸出前兩名到 site/data/mayors.json。

資料來源：https://vote.cec.gov.tw/2026-local/（中選會 115 年地方公職人員選舉開票結果）
用法：python3 scripts/fetch_cec.py
"""
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone, timedelta
from html.parser import HTMLParser
from pathlib import Path

BASE = "https://vote.cec.gov.tw/2026-local/zh-TW/TC/{code}000000000000.html"
SOURCE_PAGE = "https://vote.cec.gov.tw/2026-local/zh-TW/indexP.html"
OUT = Path(__file__).resolve().parent.parent / "site" / "data" / "mayors.json"

# 中選會選區代碼（取自中選會網站 tree-compiled.2026-local.min.json）
COUNTIES = [
    ("63000", "臺北市"), ("65000", "新北市"), ("68000", "桃園市"), ("66000", "臺中市"),
    ("67000", "臺南市"), ("64000", "高雄市"), ("10017", "基隆市"), ("10018", "新竹市"),
    ("10004", "新竹縣"), ("10005", "苗栗縣"), ("10007", "彰化縣"), ("10008", "南投縣"),
    ("10009", "雲林縣"), ("10020", "嘉義市"), ("10010", "嘉義縣"), ("10013", "屏東縣"),
    ("10002", "宜蘭縣"), ("10015", "花蓮縣"), ("10014", "臺東縣"), ("10016", "澎湖縣"),
    ("09020", "金門縣"), ("09007", "連江縣"),
]
SIX = {"臺北市", "新北市", "桃園市", "臺中市", "臺南市", "高雄市"}

# 中選會頁面沒有標示現任，這份名單需人工維護：2022 年當選、本屆再度參選的縣市長。
INCUMBENTS = {
    "臺北市": "蔣萬安", "桃園市": "張善政", "基隆市": "謝國樑", "新竹市": "高虹安",
    "苗栗縣": "鍾東錦", "南投縣": "許淑華", "屏東縣": "周春米", "連江縣": "王忠銘",
}


class TableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self._row, self._cell, self.in_tbody = [], None, None, False

    def handle_starttag(self, tag, attrs):
        if tag == "tbody":
            self.in_tbody = True
        elif self.in_tbody and tag == "tr":
            self._row = []
        elif self._row is not None and tag == "td":
            self._cell = ""

    def handle_endtag(self, tag):
        if tag == "tbody":
            self.in_tbody = False
        elif tag == "td" and self._cell is not None:
            self._row.append(self._cell.strip())
            self._cell = None
        elif tag == "tr" and self._row is not None:
            self.rows.append(self._row)
            self._row = None

    def handle_data(self, data):
        if self._cell is not None:
            self._cell += data


def fetch(code):
    req = urllib.request.Request(BASE.format(code=code), headers={"User-Agent": "election-research-bot"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def parse(html, name):
    p = TableParser()
    p.feed(html)
    cands = []
    for row in p.rows:
        if len(row) < 6:
            continue
        num, cname, _gender, votes, share, party = row[:6]
        cands.append({
            "number": int(num),
            "name": cname,
            "party": party,
            "votes": int(votes.replace(",", "")),
            "share": float(share),
            "incumbent": INCUMBENTS.get(name) == cname,
        })
    cands.sort(key=lambda c: c["votes"], reverse=True)
    st = re.search(r"已送投票所數/總投票所數:\s*(\d+)/(\d+)", html)
    upd = re.search(r"資料更新時間:(?:&nbsp;|\s)*([\d/]+\s+[\d:]+)", html)
    return {
        "county": name,
        "tier": "直轄市" if name in SIX else "縣市",
        "stationsReported": int(st.group(1)) if st else None,
        "stationsTotal": int(st.group(2)) if st else None,
        "cecUpdated": upd.group(1) if upd else None,
        "candidateCount": len(cands),
        "top2": cands[:2],
    }


def load_previous():
    try:
        prev = json.loads(OUT.read_text(encoding="utf-8"))
        return {r["county"]: r for r in prev.get("races", [])}
    except (OSError, ValueError):
        return {}


def main():
    previous = load_previous()
    races, errors, fetched = [], [], 0
    for code, name in COUNTIES:
        try:
            race = parse(fetch(code), name)
            if not race["top2"]:
                raise ValueError("頁面沒有候選人資料")
            races.append(race)
            fetched += 1
        except Exception as e:  # noqa: BLE001
            errors.append(f"{name}: {e}")
            if name in previous:  # 抓不到就沿用上一次的資料，避免縣市從頁面消失
                races.append(previous[name])
    if errors:
        print("抓取失敗（已沿用上次資料）：\n" + "\n".join(errors), file=sys.stderr)
    if fetched == 0:
        print("所有縣市都抓取失敗，不更新檔案", file=sys.stderr)
        sys.exit(1)
    tw = timezone(timedelta(hours=8))
    out = {
        "source": "中央選舉委員會 115年地方公職人員選舉開票結果",
        "sourceUrl": SOURCE_PAGE,
        "fetchedAt": datetime.now(tw).strftime("%Y-%m-%d %H:%M"),
        "cecUpdated": max((r["cecUpdated"] for r in races if r["cecUpdated"]), default=None),
        "races": races,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"寫入 {OUT}（{len(races)} 縣市，中選會更新 {out['cecUpdated']}）")


if __name__ == "__main__":
    main()
