## 專案說明（Flask + SQLite）

這是一個以 Flask 與 SQLite 打造的簡易論壇系統。所有使用者提交的文章均需經後台審核通過後才會在前台發布；提供前台瀏覽、搜尋與送出，以及後台登入管理、審核與項目 CRUD、批次操作與統計面板。

---

## 環境需求
- Python 3.9+（建議 3.10 或以上）
- pip

## 安裝與執行
1. 建立與啟用虛擬環境（可選）
   - Windows PowerShell：
     ```bash
     python -m venv .venv
     .venv\\Scripts\\Activate.ps1
     ```
2. 安裝套件
   ```bash
   pip install -r requirements.txt
   ```
3. 啟動開發伺服器
   ```bash
   python flask-sqlite-app.py
   ```
4. 造訪網站
   - 前台：`http://127.0.0.1:5000/`
   - 後台登入：`http://127.0.0.1:5000/admin/login`

## 資料庫
- SQLite 檔案位於 `instance/app.db`。
- 首次啟動會自動建立資料表。
- 主要資料表：`Item`
  - `id`（int, PK）
  - `title`（str, 必填）
  - `category`（str, 可空）
  - `description`（text, 可空）
  - `published`（bool, 預設 False）
  - `created_at`（datetime, 自動）

## 預設管理員帳密
- 帳號：`admin`
- 密碼：`admin123`
- 密碼雜湊定義於 `flask-sqlite-app.py` 的 `ADMIN_PASSWORD_HASH`，正式環境請改用環境變數或安全的設定檔，勿硬編碼。

---

## 前台頁面與功能

### 首頁 `GET /`
- 顯示項目清單（未登入後台時僅顯示已發佈）。
- 支援：
  - 依分類篩選：`?category=<分類>`
  - 依建立時間排序：`?sort=asc|desc`（預設 `desc`）
  - 分頁：`?page=<頁碼>`（每頁 10 筆）
- 模板：`templates/index.html`

### 項目詳情 `GET /item/<id>`
- 顯示單一項目的完整資訊。
- 若項目未發佈，僅後台登入者可見（一般使用者會被導回首頁）。
- 模板：`templates/detail.html`

### 搜尋 `GET /search`
- 關鍵字查詢，支援查詢範圍：
  - `?target=all|title|description`（預設 `all`）
  - `?q=關鍵字`
- 模板：`templates/search.html`

### 送出項目 `GET,POST /submit`
- 表單送出新項目。送出後預設為未發佈，需等待管理員審核。
- 欄位：`title`（必填）、`category`、`description`。
- 送出成功後會提示並導回首頁；審核通過後才會在前台公開。
- 模板：`templates/submit.html`

---

## 後台（管理者）

### 登入 `GET,POST /admin/login`
- 使用預設帳密登入後，會設定 `session` 狀態並導向主控台。
- 模板：`templates/admin_login.html`

### 登出 `GET /admin/logout`
- 清除後台登入狀態並導回前台首頁。

### 主控台 `GET /admin/dashboard`
- 顯示統計卡片：總項目數、已發佈、未發佈、分類數。
- 顯示分類統計表，可一鍵篩選該分類。
- 快速操作：管理項目、建立新項目、檢視未發佈、返回前台。
- 模板：`templates/admin_dashboard.html`

### 項目列表 `GET /admin/items`
- 支援依分類與狀態（已發佈/未發佈〔待審核〕/全部）篩選。
- 內建分頁（每頁 15 筆），依建立時間新到舊排序。
- 模板：`templates/admin_items.html`

### 新增項目 `GET,POST /admin/items/new`
- 建立新項目，標題必填，其他選填，可直接設定是否發佈。
- 成功後導回項目列表。
- 模板：`templates/admin_item_form.html`

### 編輯項目 `GET,POST /admin/items/<id>/edit`
- 編輯既有項目的標題、分類、描述、發佈狀態。
- 成功後導回項目列表。
- 模板：`templates/admin_item_form.html`

### 刪除項目 `POST /admin/items/<id>/delete`
- 刪除指定項目，成功後導回項目列表。

### 切換發佈狀態 `POST /admin/items/<id>/toggle_publish`
- 審核時可單筆將項目設為已發佈（或取消發佈）。

### 批次操作 `POST /admin/items/batch`
- 以多選清單選取多筆項目後，可執行：
  - 批次發佈 `publish`
  - 批次取消發佈 `unpublish`
  - 批次刪除 `delete`

---

## API

### 取得所有項目（需後台登入）
- `GET /api/admin/items`
- 回應範例：
```json
[
  {
    "id": 1,
    "title": "Example",
    "category": "Cat",
    "description": "...",
    "published": true,
    "created_at": "2025-01-01T12:00:00"
  }
]
```

---

## 設定與安全性建議
- 將 `SECRET_KEY` 與管理員帳密改為環境變數或使用 `.env`。
- 部署時請關閉 `debug=True`（使用 WSGI 伺服器如 gunicorn/uwsgi 搭配反向代理）。
- 若要更換資料庫，調整 `SQLALCHEMY_DATABASE_URI`。

## 常見問題（FAQ）
- 問：首頁看不到剛新增的項目？
  - 答：若未勾選發佈或未登入後台，首頁只顯示已發佈項目。請登入後台或在後台切換發佈狀態。
- 問：如何修改預設管理員密碼？
  - 答：更新 `flask-sqlite-app.py` 內 `ADMIN_PASSWORD_HASH` 或改為讀取環境變數，再重新啟動服務。
- 問：資料庫檔案在哪裡？
  - 答：`instance/app.db`。

## dbwebview

一個以 Flask + SQLite 建置的輕量級資料檢視與管理介面，已內建 `instance/app.db`。提供前台檢視、搜尋，以及後台登入與項目管理頁面。

---

### 特色
- 輕量、零安裝資料庫伺服器（內建 SQLite）
- 前台：首頁、詳細頁、搜尋頁
- 後台：登入、儀表板、項目清單、項目編輯/新增表單
- 模板採用 Jinja2，易於自訂

---

### 專案結構
```
dbwebview/
  - flask-sqlite-app.py
  - requirements.txt
  - instance/
    - app.db
  - templates/
    - admin_dashboard.html
    - admin_item_form.html
    - admin_items.html
    - admin_login.html
    - admin.html
    - base.html
    - detail.html
    - index.html
    - search.html
    - submit.html
```

---

### 快速開始（Windows PowerShell）
1) 進入專案資料夾
```powershell
cd path\to\dbwebview
```

2) 建立並啟用虛擬環境（可選，但建議）
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3) 安裝相依套件
```powershell
pip install -r requirements.txt
```

4) 設定環境變數並啟動（開發模式）
```powershell
$env:FLASK_APP = "flask-sqlite-app.py"
$env:FLASK_ENV = "development"   # 可選：啟用自動重新載入與除錯
flask run
```

預設啟動後可於 `http://127.0.0.1:5000` 存取。

如需指定埠號：
```powershell
flask run --port 8000
```

---

### 主要路由（可能依實作略有差異）
- 前台：
  - `/`：首頁
  - `/search`：搜尋頁
  - `/detail/<id>`：詳細頁
- 後台：
  - `/admin/login`：管理者登入
  - `/admin` 或 `/admin/dashboard`：儀表板
  - `/admin/items`：項目清單
  - `/admin/items/new`、`/admin/items/<id>/edit`：新增/編輯表單

請以實際程式 `flask-sqlite-app.py` 及 `templates/` 內容為準。

---

### 資料庫
- 位置：`instance/app.db`
- 類型：SQLite

若需要重新建立資料庫，請自行在程式碼中新增初始化邏輯或使用 SQLite 工具匯入結構與資料。請勿將重要資料直接覆蓋。

---

### 開發指引
- 模板在 `templates/` 目錄下，可依需求調整樣式與版型。
- 後端路由與資料存取邏輯集中於 `flask-sqlite-app.py`。
- 建議使用分支進行功能開發並提交小步 PR 以便審閱。

---

### 常見問題
- 無法啟動：
  - 確認使用的 Python 版本與虛擬環境已啟用。
  - 確認已安裝 `requirements.txt` 內全部套件。
  - 確認 `FLASK_APP` 指向 `flask-sqlite-app.py`。
- 網頁顯示模板錯誤：
  - 檢查 `templates/` 內檔名與路由渲染的一致性。
- 找不到資料庫或讀寫失敗：
  - 確認 `instance/app.db` 存在且擁有正確存取權限。

---

## Admin Panel 功能介紹（管理後台）

此專區彙整管理後台的核心能力與操作動線，協助管理者快速上手。

### 功能總覽
- 登入/登出：`/admin/login`、`/admin/logout`（Session 驗證）
- 儀表板：`/admin/dashboard`
  - 統計卡片：總項目數、已發佈、未發佈、分類數
  - 分類統計表：快速查看各分類數量並一鍵篩選
  - 快速操作：前往項目列表、新增項目、查看未發佈、返回前台
- 項目管理：`/admin/items`
  - 篩選：依分類、狀態（已發佈/未發佈/全部）
  - 分頁：每頁 15 筆，依建立時間新到舊排序
  - 單筆操作：預覽、編輯、切換發佈、刪除
  - 批次操作：發佈、取消發佈、刪除（須先勾選多筆）
- 建立/編輯項目：`/admin/items/new`、`/admin/items/<id>/edit`
  - 欄位：標題（必填）、分類、描述、是否發佈
  - 編輯頁提供快速預覽、顯示建立時間與項目 ID
- 快速切換發佈：`POST /admin/items/<id>/toggle_publish`
- 批次操作端點：`POST /admin/items/batch`
- JSON API（需登入）：`GET /api/admin/items`

### 常見使用流程
1. 使用管理員帳密登入 `/admin/login`
2. 於儀表板檢視整體概況，點選快速操作前往目標頁
3. 在 `項目管理`：
   - 先用分類/狀態篩選出目標集合
   - 視需求進行單筆或批次的發佈/下架/刪除
4. 若需新增內容，前往 `新增項目` 填寫並決定是否立即發佈

### 快速連結
- 後台登入：`/admin/login`
- 儀表板：`/admin/dashboard`
- 項目列表：`/admin/items`
- 新增項目：`/admin/items/new`
- API（JSON）：`/api/admin/items`（需登入）

### 權限與安全
- 僅登入的管理者可存取後台及 API
- 預設帳密僅供本機測試，請務必更改：
  - 將 `ADMIN_USERNAME`、`ADMIN_PASSWORD_HASH` 與 `SECRET_KEY` 以環境變數管理
  - 正式環境請關閉 `debug` 並使用反向代理 + WSGI 伺服器
- 未發佈資料僅對管理者可見，前台使用者無法直接存取

### 疑難排解
- 登不進去：確認帳密與 `SECRET_KEY` 設定，清理瀏覽器 Cookie 後重試
- 批次操作無效：需先勾選清單中的項目，並確認權限與 CSRF 設定（若有）
- 前台看不到新項目：請到後台確認是否已「發佈」

