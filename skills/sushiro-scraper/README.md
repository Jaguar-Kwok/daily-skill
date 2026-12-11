# 教識你嘅AI睇壽司郎排隊情況

語言／Language：繁體中文（香港）｜[English](README.en.md)

教你嘅 AI 助手（Muse、Claude Code、Codex、OpenCode、Cursor 等）從本儲存庫安裝 `sushiro-scraper` skill，自己查香港壽司郎即時分店及取籌排隊資料。

## 效果示範

同一條問題——揸車由將軍澳海濱公園出發、想比較泊車優惠——冇裝 skill 同裝咗 skill 嘅分別：

| 冇用 skill：睇唔到即時排隊情況，未有康城店 | 用咗 skill：AI 自己查即時排隊情況 |
|---|---|
| ![未有 skill 嘅回覆](example_screenshot/before_example.png) | ![用咗 skill 嘅回覆](example_screenshot/after_example.png) |

## 一句叫 AI 幫你裝 Skill（Prompt）

直接複製下面段 prompt，貼入你嘅 AI 助手（例如 **Muse**、Claude Code、Codex、OpenCode、Cursor 等），AI 就會自動由呢個 repo 安裝並啟用 `sushiro-scraper` skill：

### 香港中文版 prompt

```text
請幫我從 GitHub 儲存庫 https://github.com/Jaguar-Kwok/daily-skill 安裝名為 sushiro-scraper 的 skill（位置：skills/sushiro-scraper/）。
如果可以執行指令，請優先用 `npx skills add Jaguar-Kwok/daily-skill --skill sushiro-scraper -g -y` 安裝；如果無法使用 npx，請直接讀取或複製該目錄內的 SKILL.md 及 scripts/sushiro.py（後備 scripts/sushiro.sh）到你的 skills 目錄。
安裝完成後話我知，之後我問你壽司郎分店或排隊取籌情況時，請優先使用該 skill 內的 Python 腳本查詢即時數據。
```

## 示例 prompts（裝好之後可以直接問）

**簡單：**

```text
「列出旺角港鐵站附近嘅壽司郎分店，話我知邊間仲派緊籌。」
```

```text
「壽司郎油塘分店而家叫到幾多號？」
```

**進階：**

```text
我而家喺旺角港鐵站，會搭港鐵或巴士。幫我揀間最快食到嘅壽司郎
```

```text
我揸車由沙田出發。幫我揀間最快食到嘅壽司郎
```

注意：交通時間只係估計；排隊資料係 API 即時數據，隨時會變，出發前請先向壽司郎官方渠道核實。

## 手動安裝（進階用家）

### 用 skills CLI 安裝（最簡單）

[skills CLI](https://github.com/vercel-labs/skills) 會偵測你已安裝嘅 agent（opencode、Claude Code、Codex、Cursor 等），並為每個 agent 自動接駁：

```bash
# 互動模式：確認 skill 及要安裝到哪些 agent
npx skills add Jaguar-Kwok/daily-skill --skill sushiro-scraper

# 全域安裝（所有專案可用），免互動確認
npx skills add Jaguar-Kwok/daily-skill --skill sushiro-scraper -g -y
```

之後用 `npx skills update sushiro-scraper` 更新；用 `npx skills remove sushiro-scraper` 移除。

### 無 Node.js 時手動複製

```bash
cp -r skills/sushiro-scraper ~/.agents/skills/
```

（或者用符號連結：`ln -s "$(pwd)/skills/sushiro-scraper" ~/.agents/skills/sushiro-scraper`。）

助理會優先執行內置嘅 Python 腳本（`scripts/sushiro.py`，如無 Python 則改用 `scripts/sushiro.sh`），如上游 API 有變動會自行查閱文件更新腳本。

## 可以取得甚麼資料？

- **分店清單**（`list-stores`）——某位置附近最多 100 間分店，由近至遠：營業狀態、是否派籌、等候組數、地址、地區、座標。
- **分店排隊**（`store-queue`）——一間分店嘅即時取籌情況：即將叫號嘅籌號（`storeQueue`，第一個元素＝下一個叫號），並按帳枱 booth／櫃枱 counter 及訂座 reservation 變體分拆。

## 善待 API

上游（`https://sushipass.sushiro.com.hk/api/2.0`）係壽司郎香港實際營運嘅公開售票系統——免費、無需認證、真實存在。

- 切勿迴圈掃描整個分店清單。
- 即時排隊監察建議每 15 秒檢查一次，而且只查你真正關心嘅分店。
- 只讀取公開資料——出現登入牆即停手，唔係繞過。

## 非官方聲明、可接受使用及許可證

本專案屬**非官方**教育及研究用途，與壽司郎香港及 SushiPass API 營運者並無任何隸屬或認可關係；「Sushiro／壽司郎／SushiPass」為其權利人嘅商標，僅用於識別服務。

- 程式碼及文件以 [MIT 許可證](../../LICENSE) 提供，API 資料權利屬於其擁有人（詳見 [NOTICE.md](NOTICE.md)）。
- 僅供教育及研究用途。使用者須自行遵守適用法律及 API 擁有人嘅服務條款（詳見 [DISCLAIMER.md](DISCLAIMER.md)：切勿未經授權存取、濫用、過量請求、大量散發抓取或繞過安全管制）。
- 安全或下架事宜：[SECURITY.md](SECURITY.md) ／ <jaguarkwokhk@gmail.com>。

## 目錄結構

```text
skills/sushiro-scraper/
├── SKILL.md            # agent skill（sushiro-scraper）— 畀 AI 助理用
├── scripts/
│   ├── sushiro.py      # 零相依 Python 3 腳本（首選）
│   └── sushiro.sh      # Bash 後備腳本
├── README.md           # 本檔：繁體中文（香港）說明 + 安裝 skill 嘅 prompt
├── README.en.md        # English version + skill-install prompt
├── example_screenshot/ # before／after 效果示範截圖
├── NOTICE.md           # 非官方聲明及資料權利說明
├── DISCLAIMER.md       # 免責聲明及可接受使用政策
└── SECURITY.md         # 安全政策
```

本檔同 [`README.en.md`](README.en.md) 內容保持同步，只係語言唔同——英文版只載英文 prompt，香港中文版 prompt 只喺本檔出現。
