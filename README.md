# SmartBudget U｜大學生智慧記帳與消費預警系統

**資料庫管理系統期末專題** · Python Flask × SQLite

以大學生管理生活費的情境為出發點，將日常收支紀錄、消費分類統計與預算預警整合至本機網頁。使用者可以透過圖表查看消費分布，並掌握各分類的預算使用情形。

## 系統首頁

![SmartBudget U 記帳儀表板](screenshots/01-dashboard.png)

## 已實作功能

| 功能 | 說明 |
|---|---|
| 收支總覽 | 顯示選定月份的收入、支出及收支差額 |
| 交易管理（CRUD） | 新增、查詢、修改與刪除收支紀錄 |
| 消費分析 | 支出分類圓環圖、分類排行榜、各月份支出比較 |
| 區間統計 | 可切換月份、整年度或自訂日期區間 |
| 每月分類預算 | 設定與調整各支出類別的每月預算、剩餘金額與使用率 |
| 預算預警 | 低於 80% 顯示綠燈；80% 至未滿 100% 顯示黃燈；達 100% 顯示紅燈 |

## 系統架構與資料庫

瀏覽器（HTML、CSS、JavaScript） → Flask（Python） → SQLite

| 資料表 | 用途 |
|---|---|
| Users | 使用者識別 |
| Categories | 收入與支出分類 |
| Transactions | 日期、分類、金額、備註及使用者關聯 |
| Budgets | 各月份、各使用者及各分類的預算設定 |

交易與預算透過使用者、分類的關聯欄位連結；預算依月份及分類獨立計算。SQL 查詢及彙總結果提供網頁統計和預警資料。

[資料表結構 schema.sql](schema.sql) · [後端 app.py](app.py) · [網頁 index.html](templates/index.html) · [樣式 style.css](static/style.css)

## 實作驗證（2026/12/24）

以下為組員操作測試資料的實際畫面，並非真實個人帳務，也不是問卷結果。各圖取自不同操作階段。

### 消費分析

年度統計測試：11 月支出 10,000 元、12 月初始支出 3,650 元，年度合計 13,650 元。

![年度消費分析](screenshots/04-annual-analysis.png)

### 預算預警

以餐飲支出 500 元為例，調整預算驗證三種預警狀態。

| 狀態 | 預算 | 使用率 | 剩餘金額 |
|---|---:|---:|---:|
| 綠燈：正常 | 5,000 | 10.0% | 4,500 |
| 黃燈：接近上限 | 600 | 83.3% | 100 |
| 紅燈：已達／超出預算 | 100 | 500.0% | −400 |

![綠燈](screenshots/02-budget-normal.png)

![黃燈](screenshots/05-budget-warning.png)

![紅燈](screenshots/03-budget-exceeded.png)

### 交易 CRUD

| 操作 | 實作驗證 |
|---|---|
| Create 新增 | 新增收支表單及交易明細；黃燈測試畫面另可見新增的生活費收入 1,000 元 |
| Read 查詢 | 檢視交易明細與分類統計 |
| Update 修改 | 交通費 150 元改為 120 元，支出合計由 3,650 元更新為 3,620 元 |
| Delete 刪除 | 確認刪除交通費 120 元後，支出合計更新為 3,500 元，交易筆數由 4 筆變為 3 筆 |

**新增交易表單**

![新增收支](screenshots/06-add-transaction.png)

**修改交通費：150 元 → 120 元**

![修改表單](screenshots/07-edit-transaction.png)

![修改後統計更新](screenshots/08-edit-result.png)

**刪除交通費：確認提示與刪除結果**

![刪除確認](screenshots/09-delete-confirm.png)

![刪除後統計更新](screenshots/10-delete-result.png)

## Windows 快速開始

1. 點選 GitHub 上方 **Code → Download ZIP**，下載後按右鍵選「全部解壓縮」。
2. 安裝 [Python 3.10 以上版本](https://www.python.org/downloads/windows/)，安裝時勾選加入 PATH。首次安裝 Flask 需要網路。
3. 雙擊 **START_HERE.cmd**，保留黑色視窗。程式會開啟預設瀏覽器；也可開啟黑色視窗 READY 後方的網址（優先使用 5000，若已占用會自動換埠）。
4. 首次啟動時，收入、支出與收支差額為 0 元，沒有預設預算。可新增交易與預算自行測試。
5. 用完後在黑色視窗按 Ctrl+C 停止服務。

若啟動腳本無法執行，可在專案資料夾開啟終端機：

```bat
python -m pip install -r requirements.txt
python app.py
```

再依終端機顯示的本機網址開啟網頁。

## 目前範圍與後續規劃

本作品為單人本機展示版，採規則式預算預警，未宣稱具備 AI 支出預測、銀行同步、多人登入或已完成的 Android App。

SQLite 資料保存在同一資料夾的 `SmartBudget.db`，重新開啟會沿用原資料。備份時請先關閉程式。請勿上傳使用中的個人資料庫或公開部署此版本。

YouTube 操作展示影片：待補充連結。
