# 2026 九合一選舉觀察

靜態網站，透過 GitHub Actions 自動部署到 GitHub Pages。

| 頁面 | 內容 |
| --- | --- |
| `site/index.html` | 22 縣市長得票前兩名（候選人、政黨、得票數、得票率、開票率；底線＝現任爭取連任） |
| `site/council.html` | 22 縣市議員各選區得票（安全名單、邊緣、婦女保障；底線＝現任議員） |

## 資料

資料來源為中選會開票網站（https://vote.cec.gov.tw/2026-local/）。執行下列指令會重新抓取：

```bash
python3 scripts/fetch_cec.py
```

```bash
python3 scripts/fetch_cec_council.py
```

分別寫入 `site/data/mayors.json` 與 `site/data/councils.json`。GitHub Actions 開票當晚每 15 分鐘自動執行兩支腳本並重新部署。

中選會頁面沒有標示現任，需人工維護：

- 縣市長：`scripts/fetch_cec.py` 的 `INCUMBENTS`
- 縣市議員：`scripts/council_incumbents.json`（22 縣市；來源與人工校正見檔案內 `_note`）

## 本機預覽

```bash
cd site && python3 -m http.server 8000
```

## 啟用 GitHub Pages（只需設定一次）

Repo → Settings → Pages → Build and deployment → Source 選 **GitHub Actions**。
