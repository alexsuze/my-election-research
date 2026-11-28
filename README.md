# 2026 九合一選舉觀察

靜態網站，透過 GitHub Actions 自動部署到 GitHub Pages。

| 頁面 | 內容 |
| --- | --- |
| `site/index.html` | 總覽：政黨席次、方格版圖、最接近的選戰 |
| `site/races.html` | 22 縣市長逐一結果（可篩選六都／未定） |
| `site/referendum.html` | 公投第 22 案：同意票 vs. 門檻、開票進度 |

所有數字都來自 `site/data/results.json`。更新結果只要改這個檔案並 push，網站就會自動重新部署。

- `status`：`declared`（宣布當選）、`leading`（領先中）、`tossup`（拉鋸）
- `votes` 為 `null` 時，頁面顯示「—」
- `grid` 是方格版圖上的 `[欄, 列]` 位置

## 本機預覽

```bash
cd site && python3 -m http.server 8000
```

## 啟用 GitHub Pages（只需設定一次）

Repo → Settings → Pages → Build and deployment → Source 選 **GitHub Actions**。

> 目前資料為 2026-11-28 晚間開票中的快照，非中選會正式結果。
