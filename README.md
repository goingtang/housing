# 房貸／租屋／買房決策工具

單一 HTML 頁面（`index.html`），直接用瀏覽器開啟即可使用。

功能包含：房貸／寬限期試算、銀行利率對照、買房總成本、提前還款、租 vs 買損益平衡、六都租屋補助自檢、房地合一稅試算、六都實價決策台、預算找區、行政區排行與量價象限、逐筆成交與預售建案查詢、國產署標售、法拍、看屋清單等。

## 資料檔（assets/）

「社區／門牌逐筆查詢」「低估掃描」讀取 `assets/records/*.json`，「預售建案查詢」讀取 `assets/presale/*.json`，主頁內的行政區統計為 `index.html` 的 `var LVR=`。三者都由 `scripts/build_assets.py` 從內政部不動產成交案件實際資訊（政府資料開放授權條款第 1 版）最新兩季季度批次檔產生，篩選規則一致。季別、筆數與整理日期記在 `assets/meta.json`。

「同門牌長期走勢」讀取 `assets/history/*.json`，由 `scripts/build_history.py` 從最近 20 季季度檔產生（缺的季別加 `--download` 自動下載）。

「房貸條件」頁讀取兩個檔案，都只用官方原值：

- `assets/moi-loans.json`：由 `scripts/build_moi_loans.py` 從住宅統計（E3030）的三個官方 CSV 產生，內容是本季新增購屋貸款的平均利率、成數、期數。
- `assets/moi-afford.json`：由 `scripts/build_moi_affordability.py` 從「房價負擔能力統計」季報 PDF（E1050）產生，內容是房貸負擔率與房價所得比。腳本會核對 PDF 雜湊與 `data/moi/manifest.json` 一致，並檢查每季官方公布的季變動值等於前後兩季的差。

官方原始檔（E3030、E4040、E1050，2026-12-27 下載）放在 `data/moi/`，說明見 `data/moi/README.md`。內政部不動產資訊平台會擋自動化連線，所以這兩組資料不接進自動更新；換季時用 `scripts/moi_browser_fetch.js` 手動下載新檔、更新 `data/moi/`，再執行：

```bash
python3 scripts/build_moi_loans.py data/moi/E3030 assets --downloaded YYYY-MM-DD
python3 scripts/build_moi_affordability.py data/moi assets --downloaded YYYY-MM-DD
python3 scripts/build_pages.py .
```

### 自動更新

`.github/workflows/update-data.yml` 每月 2、12、22 日執行 `scripts/update_data.py`：

1. 讀 `assets/meta.json` 的最新季，試下載下一季季度檔。
2. 有新資料就重建資料檔與 LVR，並以 `scripts/roll_season.py` 更新頁面上的季別、資料期間與筆數，`scripts/build_pages.py` 更新資料來源頁。
3. 開一個 PR 給站長審核，合併後網站才會更新。

手動重建（官方更正資料時）：在 GitHub Actions 頁面手動執行並勾選 force，或本機執行

```bash
python3 scripts/update_data.py --force
```

本工具僅供試算參考，不構成投資建議。

## 網站子頁面

專欄、使用手冊、法律聲明、資料來源頁，以及 `sitemap.xml`、`robots.txt`、`CNAME`，都由 `scripts/build_pages.py` 產生。修改內容請改這支程式，再執行：

```bash
python3 scripts/build_pages.py .
```

網址：https://housing.kimrich.com/ （GitHub Pages 自訂網域）
