# 教識你嘅AI用 Wheels Router 規劃香港及全球公共交通路線

語言／Language：繁體中文（香港）｜[English](README.en.md)

教你嘅 AI 助手（Muse、Claude Code、Codex、OpenCode、Cursor 等）從本儲存庫安裝 `wheels-router` skill，直接透過 **Wheels Router API**（`engine.justusewheels.com`）規劃香港多模式交通路線（港鐵、巴士、小巴、電車、渡輪、步行，連車費及轉乘優惠），並支援 **Transitous** 全球／後備規劃及 **OpenStreetMap Nominatim** 地點搜尋（無需 API key，亦無需架設 MCP 伺服器）。建議連同本儲存庫嘅 [`hk-transport`](../hk-transport/README.md) skill 一齊安裝，搵出最佳路線後自動以香港官方實時到站數據更新出發及預計到達時間。

## 一句叫 AI 幫你裝 Skill（Prompt）

直接複製下面段 prompt，貼入你嘅 AI 助手（例如 **Muse**、Claude Code、Codex、OpenCode、Cursor 等），AI 就會自動由呢個 repo 安裝並啟用 `wheels-router` skill：

### 香港中文版 prompt

```text
請幫我從 GitHub 儲存庫 https://github.com/Jaguar-Kwok/daily-skill 同時安裝 wheels-router（位置：skills/wheels-router/）及 hk-transport（位置：skills/hk-transport/）兩個 skill。
如果可以執行指令，請優先用 `npx skills add Jaguar-Kwok/daily-skill --skill wheels-router --skill hk-transport -g -y` 安裝；如果無法使用 npx，請直接讀取或複製該兩個目錄內的 SKILL.md 及 scripts/ 到你的 skills 目錄。
安裝完成後話我知，之後我問你點樣搭車、交通路線或轉車規劃時，請優先用 wheels-router 規劃 5 條路線，再自動用 hk-transport 更新最佳路線嘅實時到站及預計到達時間。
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
我想聽朝 9 點前由將軍澳工業邨去中環國際金融中心，幫我規劃最快同最平嘅搭車方案
```

```text
幫我規劃由東京站去澀谷嘅地鐵路線
```

## 手動安裝（進階用家）

### 用 skills CLI 安裝（最簡單）

[skills CLI](https://github.com/vercel-labs/skills) 會偵測你已安裝嘅 agent（opencode、Claude Code、Codex、Cursor 等），並為每個 agent 自動接駁：

```bash
# 互動模式：確認 skill 及要安裝到哪些 agent
npx skills add Jaguar-Kwok/daily-skill --skill wheels-router --skill hk-transport

# 全域安裝（所有專案可用），免互動確認（建議連同 hk-transport 一齊安裝以取得實時到站時間）
npx skills add Jaguar-Kwok/daily-skill --skill wheels-router --skill hk-transport -g -y
```

之後用 `npx skills update wheels-router` 更新；用 `npx skills remove wheels-router` 移除。

### 無 Node.js 時手動複製

```bash
cp -r skills/wheels-router ~/.agents/skills/
```

（或者用符號連結：`ln -s "$(pwd)/skills/wheels-router" ~/.agents/skills/wheels-router`。）

## 數據源注意事項

- **Wheels Router API**（`engine.justusewheels.com/v1/plan`）限制為每 2 分鐘最多 20 次請求，並建議啟用 `gzip` 壓縮及附帶 `User-Agent`（內置腳本已自動處理）。
- 若 Wheels Router 上游暫時異常（例如上游 MOTIS 回傳 `INVALID_ORIGIN`）或查詢香港以外地點，Python 及 Bash 腳本均會自動切換至 **Transitous**（`api.transitous.org/api/v5/plan`）並如實提示（Transitous 後備路線不含車費）。
- **實時到站時間**：Wheels Router 及 Transitous 路線基於靜態 GTFS 時間表；如已同時安裝 [`hk-transport`](../hk-transport/README.md)，AI 會自動為最佳路線查詢官方實時到站時間並更新預計到達時間；若未安裝 `hk-transport`，AI 會主動提醒你將缺少實時到站數據。
- 程式碼及文件以 [MIT 許可證](../../LICENSE) 提供。

## 目錄結構

```text
skills/wheels-router/
├── SKILL.md                 # agent skill（wheels-router）— 畀 AI 助理用
├── scripts/
│   ├── wheels_router.py     # 零相依 Python 3 腳本（首選，含自動 Transitous 後備）
│   └── wheels_router.sh     # Bash 後備腳本
├── README.md                # 本檔：繁體中文（香港）說明 + 安裝 skill 嘅 prompt
└── README.en.md             # English version + skill-install prompt
```

本檔同 [`README.en.md`](README.en.md) 內容保持同步，只係語言唔同——英文版只載英文 prompt，香港中文版 prompt 只喺本檔出現。
