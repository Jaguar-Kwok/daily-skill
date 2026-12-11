# 教識你嘅AI用 Transitous 規劃香港及全球公共交通路線

語言／Language：繁體中文（香港）｜[English](README.en.md)

教你嘅 AI 助手（Muse、Claude Code、Codex、OpenCode、Cursor 等）從本儲存庫安裝 `transitous-router` skill，直接透過 **Transitous MOTIS 2 API**（`api.transitous.org`）規劃香港及全球多模式交通路線（港鐵、鐵路、巴士、電車、渡輪、步行）並配合 **OpenStreetMap Nominatim** 地點搜尋（無需 API key，亦無需架設 MCP 伺服器）。AI 會記住你偏好「較少轉車」定「較短車程」（如未曾設定，會提供 3 個模擬情境畀你揀再跟進額外要求），並建議連同本儲存庫嘅 [`hk-transport`](../hk-transport/README.md) skill 一齊安裝，搵出最佳路線後自動以香港官方實時到站數據更新出發及預計到達時間。

## 一句叫 AI 幫你裝 Skill（Prompt）

直接複製下面段 prompt，貼入你嘅 AI 助手（例如 **Muse**、Claude Code、Codex、OpenCode、Cursor 等），AI 就會自動由呢個 repo 安裝並啟用 `transitous-router` 同 `hk-transport`：

### 香港中文版 prompt

```text
請幫我從 GitHub 儲存庫 https://github.com/Jaguar-Kwok/daily-skill 同時安裝 transitous-router（位置：skills/transitous-router/）及 hk-transport（位置：skills/hk-transport/）兩個 skill。
如果可以執行指令，請優先用 `npx skills add Jaguar-Kwok/daily-skill --skill transitous-router --skill hk-transport -g -y` 安裝；如果無法使用 npx，請直接讀取或複製該兩個目錄內的 SKILL.md 及 scripts/ 到你的 skills 目錄。
安裝完成後話我知，之後我問你點樣搭車、交通路線或轉車規劃時，請優先用 transitous-router 規劃 5 條路線，按我嘅轉車／車程偏好揀出最佳路線，再自動用 hk-transport 更新最佳路線嘅實時到站及預計到達時間。
```

## 示例 prompts（裝好之後可以直接問）

**簡單：**

```text
「而家由金鐘去旺角點搭車最快？」
```

```text
「油塘港鐵站 A2 出口去香港國際機場有咩公共交通路線？」
```

**進階：**

```text
我想聽朝 9 點前由將軍澳工業邨去中環國際金融中心，最多轉一次車，幫我規劃路線
```

```text
幫我規劃由東京站去澀谷嘅地鐵路線
```

## 手動安裝（進階用家）

### 用 skills CLI 安裝（最簡單）

[skills CLI](https://github.com/vercel-labs/skills) 會偵測你已安裝嘅 agent（opencode、Claude Code、Codex、Cursor 等），並為每個 agent 自動接駁：

```bash
# 互動模式：確認 skill 及要安裝到哪些 agent
npx skills add Jaguar-Kwok/daily-skill --skill transitous-router --skill hk-transport

# 全域安裝（所有專案可用），免互動確認（建議連同 hk-transport 一齊安裝以取得實時到站時間）
npx skills add Jaguar-Kwok/daily-skill --skill transitous-router --skill hk-transport -g -y
```

之後用 `npx skills update transitous-router` 更新；用 `npx skills remove transitous-router` 移除。

### 無 Node.js 時手動複製

```bash
cp -r skills/transitous-router skills/hk-transport ~/.agents/skills/
```

（或者用符號連結：`ln -s "$(pwd)/skills/transitous-router" ~/.agents/skills/transitous-router`。）

## 數據源及 Transitous 使用政策

本 skill 嚴格遵守 [Transitous API 使用政策](https://transitous.org/api/)：

- **開源及非商業用途**：Transitous 由社群義工免費提供，**僅限開源及非商業用途**（不可用於商業服務）。
- **輕量使用及識別標頭**：內置腳本只存取正式端點 `https://api.transitous.org/api/v5/plan`（絕不存取 staging 或內部 MOTIS 節點），並自動附帶 `gzip` 壓縮及含應用程式名稱、版本及聯絡網址嘅 `User-Agent`；請避免大量或輪詢請求（保持遠低於每 24 小時 720 次 `/plan` 請求）。
- **資料來源標註（Attribution）**：路線資料來自 [Transitous 資料來源](https://transitous.org/sources/)；地圖及地點搜尋資料 `© OpenStreetMap contributors`（ODbL）。如覺得服務幫到手，歡迎支持 [Transitous 捐款頁面](https://transitous.org/donate/)。
- **實時到站時間**：Transitous 路線基於靜態 GTFS 時間表（亦不含車費資料）；如已同時安裝 [`hk-transport`](../hk-transport/README.md)，AI 會自動為最佳路線查詢香港官方實時到站時間並更新預計到達時間；若未安裝 `hk-transport`，AI 會主動提醒你將缺少實時到站數據。
- **個人化路線偏好**：AI 會先檢查記憶中有冇記錄你對「轉車次數 vs 乘車時間」嘅偏好；如未曾回答，會提供 3 組模擬情境（每組 3 個選項）並喺最後跟進你嘅明確要求（例如步行距離、偏好／避開交通工具、無障礙路線等），綜合後將你嘅出行習慣寫入記憶。
- 程式碼及文件以 [MIT 許可證](../../LICENSE) 提供。

## 目錄結構

```text
skills/transitous-router/
├── SKILL.md                 # agent skill（transitous-router）— 畀 AI 助理用
├── scripts/
│   ├── transitous_router.py     # 零相依 Python 3 腳本（首選，Transitous MOTIS 2 + Nominatim）
│   └── transitous_router.sh     # Bash 後備腳本
├── README.md                # 本檔：繁體中文（香港）說明 + 安裝 skill 嘅 prompt
└── README.en.md             # English version + skill-install prompt
```

本檔同 [`README.en.md`](README.en.md) 內容保持同步，只係語言唔同——英文版只載英文 prompt，香港中文版 prompt 只喺本檔出現。
