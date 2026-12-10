# 教識你嘅AI睇香港泊車空位同充電站

語言／Language：繁體中文（香港）｜[English](README.en.md)

教你嘅 AI 助手（Muse、Claude Code、Codex、OpenCode、Cursor 等）從本儲存庫安裝 `hk-parking` skill，自己查香港各區停車場即時空位、高度限制、街邊咪錶／感應器泊車位同電動車充電站（全數採用香港政府及公營機構公開數據，無需 API key）。

## 一句叫 AI 幫你裝 Skill（Prompt）

直接複製下面段 prompt，貼入你嘅 AI 助手（例如 **Muse**、Claude Code、Codex、OpenCode、Cursor 等），AI 就會自動由呢個 repo 安裝並啟用 `hk-parking` skill：

### 香港中文版 prompt

```text
請幫我從 GitHub 儲存庫 https://github.com/Jaguar-Kwok/daily-skill 安裝名為 hk-parking 的 skill（位置：skills/hk-parking/）。
如果可以執行指令，請優先用 `npx skills add Jaguar-Kwok/daily-skill --skill hk-parking -g -y` 安裝；如果無法使用 npx，請直接讀取或複製該目錄內的 SKILL.md 及 scripts/hk_parking.py（後備 scripts/hk_parking.sh）到你的 skills 目錄。
安裝完成後話我知，之後我問你香港停車場空位、街邊咪錶位或電動車充電站時，請優先使用該 skill 內的 Python 腳本查詢即時公開數據。
```

## 示例 prompts（裝好之後可以直接問）

**簡單：**

```text
「旺角朗豪坊附近 1 公里內邊個停車場仲有私家車空位？」
```

```text
「香港科學園而家仲有幾多個普通車位同電動車位？」
```

**進階：**

```text
我揸緊高身 SUV（高度 2.0 米）去尖沙咀海港城，想搵附近有位又夠高、最好有電動車充電位嘅停車場
```

```text
而家喺將軍澳工業邨駿盈街附近，幫我查附近停車場同街邊咪錶位空位
```

注意：停車場空位及收費資料由官方公開數據提供，隨時會變，出發前請以現場顯示為準。

## 手動安裝（進階用家）

### 用 skills CLI 安裝（最簡單）

[skills CLI](https://github.com/vercel-labs/skills) 會偵測你已安裝嘅 agent（opencode、Claude Code、Codex、Cursor 等），並為每個 agent 自動接駁：

```bash
# 互動模式：確認 skill 及要安裝到哪些 agent
npx skills add Jaguar-Kwok/daily-skill --skill hk-parking

# 全域安裝（所有專案可用），免互動確認
npx skills add Jaguar-Kwok/daily-skill --skill hk-parking -g -y
```

之後用 `npx skills update hk-parking` 更新；用 `npx skills remove hk-parking` 移除。

### 無 Node.js 時手動複製

```bash
cp -r skills/hk-parking ~/.agents/skills/
```

（或者用符號連結：`ln -s "$(pwd)/skills/hk-parking" ~/.agents/skills/hk-parking`。）

## 數據源注意事項

- **中電（CLP）充電站端點**喺部分網絡環境下可能會回傳 `HTTP 403`，屬上游限制；遇上時會自動提示並改用 EPD 或 One-Stop 數據。
- **`pilotsmartke.gov.hk`（EKEO）及 `nmospiot.gov.hk`（非咪錶感應器）** 屬先導計劃網域，日後網址有機會變動；如腳本過時，skill 會指示 AI 從官方文件更新腳本。
- 數據均來自香港公開數據（data.gov.hk／CSDI／公營機構），程式碼及文件以 [MIT 許可證](../../LICENSE) 提供。

## 目錄結構

```text
skills/hk-parking/
├── SKILL.md           # agent skill（hk-parking）— 畀 AI 助理用
├── scripts/
│   ├── hk_parking.py  # 零相依 Python 3 腳本（首選）
│   └── hk_parking.sh  # Bash 後備腳本
├── README.md          # 本檔：繁體中文（香港）說明 + 安裝 skill 嘅 prompt
└── README.en.md       # English version + skill-install prompt
```

本檔同 [`README.en.md`](README.en.md) 內容保持同步，只係語言唔同——英文版只載英文 prompt，香港中文版 prompt 只喺本檔出現。
