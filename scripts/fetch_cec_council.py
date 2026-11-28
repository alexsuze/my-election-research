#!/usr/bin/env python3
"""從中選會開票網站抓取 22 縣市議員各選區得票，輸出到 site/data/councils.json。

資料來源：https://vote.cec.gov.tw/2026-local/（中選會 115 年地方公職人員選舉開票結果）
選區清單取自中選會網站的選區樹狀資料（tree-compiled.2026-local.min.json）。
用法：python3 scripts/fetch_cec_council.py
"""
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from html.parser import HTMLParser
from pathlib import Path

ROOT = "https://vote.cec.gov.tw/2026-local"
TREE_URL = f"{ROOT}/assets/def/tree-compiled.2026-local.min.json"
PAGE_URL = ROOT + "/zh-TW/{prefix}/{code}{no}0000000000.html"
SOURCE_PAGE = f"{ROOT}/zh-TW/indexP.html"
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "site" / "data" / "councils.json"
INCUMBENTS = HERE / "council_incumbents.json"
COUNCIL_NODE = "qbd0"  # 樹狀資料中「直轄市議員 縣市議員」節點
KIND = {"T1": "區域", "T2": "平地原住民", "T3": "山地原住民"}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "election-research-bot"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def short_area(name):
    """「北投區」→「北投」；去掉字尾後少於兩字就保留原名（如「東區」）。"""
    return name[:-1] if len(name) > 2 and name[-1] in "區市鄉鎮" else name


def districts_from_tree(tree):
    """列出每個縣市的議員選區：(縣市代碼, 縣市名, 選區號, 網址前綴, 區域名稱)。"""
    out = []
    for ck in tree["_AREAROOT"]["next"]:
        county = tree[ck]
        nxt = next((o["mutations"]["next"] for o in county.get("overrides", [])
                    if o["conditions"].get("ancestors") == [COUNCIL_NODE]), None)
        if not isinstance(nxt, list):
            raise ValueError(f"{county['zh']} 找不到議員選區")
        for key in nxt:
            entry = tree[key]
            prefix = {"rbd0": "T2", "sbd0": "T3"}.get(entry[3], "T1") if len(entry) >= 5 else "T1"
            towns = [tree[a][2] for a in entry[-1] if isinstance(tree.get(a), list)]
            area = KIND[prefix] if prefix != "T1" else "、".join(dict.fromkeys(short_area(t) for t in towns))
            out.append((county["serial"]["c"], county["zh"], entry[2], prefix, area))
    return out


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


def num(pattern, html):
    m = re.search(pattern, html)
    return int(m.group(1)) if m else None


def is_incumbent(name, names):
    return any(name == n or name.startswith(n + " ") for n in names)


def parse(html, county, no, prefix, area, incumbents):
    p = TableParser()
    p.feed(html)
    cands = []
    for row in p.rows:
        if len(row) < 6:
            continue
        number, name, gender, votes, share, party = row[:6]
        cands.append({
            "no": int(number), "name": name, "gender": gender, "party": party,
            "votes": int(votes.replace(",", "")), "share": float(share),
            "inc": is_incumbent(name, incumbents),
        })
    if not cands:
        raise ValueError("頁面沒有候選人資料")
    cands.sort(key=lambda c: c["votes"], reverse=True)
    title = re.search(r"<b>[^<]*?(第\d+選舉區[^<\s]*)", html)
    st = re.search(r"已送投票所數/總投票所數:\s*(\d+)/(\d+)", html)
    upd = re.search(r"資料更新時間:(?:&nbsp;|\s)*([\d/]+\s+[\d:]+)", html)
    return {
        "no": int(no),
        "name": title.group(1) if title else f"第{int(no)}選舉區",
        "kind": KIND[prefix],
        "area": area,
        "seats": num(r"應選人數:\s*(\d+)", html),
        "women": num(r"婦女應當選名額:\s*(\d+)", html) or 0,
        "sent": int(st.group(1)) if st else None,
        "total": int(st.group(2)) if st else None,
        "updated": upd.group(1) if upd else None,
        "candidates": cands,
    }


def load_previous():
    try:
        prev = json.loads(OUT.read_text(encoding="utf-8"))
        return {(c["county"], d["no"]): d for c in prev.get("counties", []) for d in c["districts"]}
    except (OSError, ValueError, KeyError):
        return {}


def main():
    incumbents = json.loads(INCUMBENTS.read_text(encoding="utf-8"))
    districts = districts_from_tree(json.loads(get(TREE_URL)))
    previous = load_previous()

    def work(item):
        code, county, no, prefix, area = item
        try:
            html = get(PAGE_URL.format(prefix=prefix, code=code, no=no))
            return item, parse(html, county, no, prefix, area, incumbents.get(county, [])), None
        except Exception as e:  # noqa: BLE001
            return item, previous.get((county, int(no))), f"{county} 第{int(no)}選區: {e}"

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(work, districts))

    counties, errors, fetched = {}, [], 0
    for (code, county, *_), data, err in results:
        c = counties.setdefault(county, {"county": county, "code": code,
                                         "hasIncumbentList": county in incumbents, "districts": []})
        if err:
            errors.append(err)
        else:
            fetched += 1
        if data:  # 抓不到就沿用上一次的資料
            c["districts"].append(data)
    if errors:
        print(f"抓取失敗 {len(errors)} 個選區（已沿用上次資料）：\n" + "\n".join(errors), file=sys.stderr)
    if fetched == 0:
        print("所有選區都抓取失敗，不更新檔案", file=sys.stderr)
        sys.exit(1)

    tw = timezone(timedelta(hours=8))
    updates = [d["updated"] for c in counties.values() for d in c["districts"] if d.get("updated")]
    out = {
        "source": "中央選舉委員會 115年地方公職人員選舉開票結果",
        "sourceUrl": SOURCE_PAGE,
        "fetchedAt": datetime.now(tw).strftime("%Y-%m-%d %H:%M"),
        "cecUpdated": max(updates, default=None),
        "counties": list(counties.values()),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"寫入 {OUT}（{len(counties)} 縣市、{fetched}/{len(districts)} 選區，中選會更新 {out['cecUpdated']}）")


if __name__ == "__main__":
    main()
