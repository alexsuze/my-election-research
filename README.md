# 2026 九合一選舉觀察

靜態網站，透過 GitHub Actions 自動部署到 GitHub Pages。

| 頁面 | 內容 |
| --- | --- |
| `site/index.html` | 22 縣市長得票前兩名（候選人、政黨、得票數、得票率；底線＝現任爭取連任） |

## 資料

資料來源為中選會開票網站（https://vote.cec.gov.tw/2026-local/）。執行下列指令會重新抓取並寫入 `site/data/mayors.json`：

```bash
python3 scripts/fetch_cec.py
```

中選會頁面沒有標示現任，現任名單寫在 `scripts/fetch_cec.py` 的 `INCUMBENTS`，需人工維護。

## 本機預覽

```bash
cd site && python3 -m http.server 8000
```

## 啟用 GitHub Pages（只需設定一次）

Repo → Settings → Pages → Build and deployment → Source 選 **GitHub Actions**。
