# 教識你嘅AI睇香港巴士同港鐵即時到站時間

語言／Language：繁體中文（香港）｜[English](README.en.md)

教你嘅 AI 助手（Muse、Claude Code、Codex、OpenCode、Cursor 等）從本儲存庫安裝 `hk-transport` skill，直接查香港港鐵、輕鐵、港鐵巴士、九巴／龍運、城巴同新大嶼山巴士嘅即時到站時間（全數使用官方公開數據 API，無需 API key，亦唔使自己架設 MCP 伺服器）。

## 一句叫 AI 幫你裝 Skill（Prompt）

直接複製下面段 prompt，貼入你嘅 AI 助手（例如 **Muse**、Claude Code、Codex、OpenCode、Cursor 等），AI 就會自動由呢個 repo 安裝並啟用 `hk-transport` skill：

### 香港中文版 prompt

```text
請幫我從 GitHub 儲存庫 https://github.com/Jaguar-Kwok/daily-skill 安裝名為 hk-transport 的 skill（位置：skills/hk-transport/）。
如果可以執行指令，請優先用 `npx skills add Jaguar-Kwok/daily-skill --skill hk-transport -g -y` 安裝；如果無法使用 npx，請直接讀取或複製該目錄內的 SKILL.md、references/catalogues.md 及 scripts/hk_transport.py（後備 scripts/hk_transport.sh）到你的 skills 目錄。
安裝完成後話我知，之後我問你香港巴士、港鐵、輕鐵或港鐵巴士到站時間時，請優先使用該 skill 內的 Python 腳本查詢即時數據。
```

## 示例 prompts（裝好之後可以直接問）

**簡單：**

```text
「金鐘站港島線往柴灣方向下班車幾時到？」
```

```text
「輕鐵屯門站而家各月台下班車要等幾耐？」
```

**進階：**

```text
幫我查城巴 969 喺天水圍西鐵站下班車幾時到
```

```text
幫我查港鐵巴士 K12 而家各站到站時間，同埋講下係咪即時 GPS 數據
```

## 手動安裝（進階用家）

### 用 skills CLI 安裝（最簡單）

[skills CLI](https://github.com/vercel-labs/skills) 會偵測你已安裝嘅 agent（opencode、Claude Code、Codex、Cursor 等），並為每個 agent 自動接駁：

```bash
# 互動模式：確認 skill 及要安裝到哪些 agent
npx skills add Jaguar-Kwok/daily-skill --skill hk-transport

# 全域安裝（所有專案可用），免互動確認
npx skills add Jaguar-Kwok/daily-skill --skill hk-transport -g -y
```

之後用 `npx skills update hk-transport` 更新；用 `npx skills remove hk-transport` 移除。

### 無 Node.js 時手動複製

```bash
cp -r skills/hk-transport ~/.agents/skills/
```

（或者用符號連結：`ln -s "$(pwd)/skills/hk-transport" ~/.agents/skills/hk-transport`。）

## 數據源注意事項

- **新巴（NWFB）** 上游已無數據；請使用城巴（CTB）或新大嶼山巴士（NLB）。
- **新大嶼山巴士（NLB）** 官方 API 無提供路線查站端點，查詢前需要站點編號。
- **城巴完整路線表** 需時約 14 秒，腳本會快取喺 `/tmp/` 內重用。
- 所有數據均來自香港公開數據（城巴、新大嶼山巴士、九巴／龍運、港鐵公司）；程式碼及文件以 [MIT 許可證](../../LICENSE) 提供。

## 目錄結構

```text
skills/hk-transport/
├── SKILL.md                  # agent skill（hk-transport）— 畀 AI 助理用
├── scripts/
│   ├── hk_transport.py       # 零相依 Python 3 腳本（首選）
│   └── hk_transport.sh       # Bash 後備腳本
├── references/
│   └── catalogues.md         # 港鐵、輕鐵及港鐵巴士車站／路線代碼表
├── README.md                 # 本檔：繁體中文（香港）說明 + 安裝 skill 嘅 prompt
└── README.en.md              # English version + skill-install prompt
```

本檔同 [`README.en.md`](README.en.md) 內容保持同步，只係語言唔同——英文版只載英文 prompt，香港中文版 prompt 只喺本檔出現。
