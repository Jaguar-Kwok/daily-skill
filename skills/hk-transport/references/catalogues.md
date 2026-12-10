# Hong Kong Transport Static Catalogues

Transcribed from the official MTR / Light Rail / MTR Bus data dictionaries in `Jaguar-Kwok/cloudflare-worker-mcp`. None of these three APIs provide a name-to-code lookup endpoint.

## 1. MTR Heavy Rail Lines & Stations

### Lines and UP/DOWN Terminal Directions

| Line Code | Name | UP towards | DOWN towards |
|---|---|---|---|
| `AEL` | Airport Express | `AIR`, `AWE` | `HOK` |
| `TCL` | Tung Chung Line | `TUC` | `HOK` |
| `TML` | Tuen Ma Line | `TUM` | `WKS` |
| `TKL` | Tseung Kwan O Line | `POA`, `LHP` | `TIK`, `NOP` |
| `EAL` | East Rail Line | `LMC`, `LOW`, `SHS`, `TAP`, `RAC`, `FOT`, `SHT` | `ADM`, `HUH`, `MKK` |
| `SIL` | South Island Line | `SOH` | `ADM` |
| `TWL` | Tsuen Wan Line | `TSW` | `CEN` |
| `ISL` | Island Line | `CHW` | `KET` |
| `KTL` | Kwun Tong Line | `TIK` | `WHA` |
| `DRL` | Disneyland Resort Line | `SUN` | `DIS` |

### Stations by Line

- **AEL (Airport Express):** `HOK` Hong Kong, `KOW` Kowloon, `TSY` Tsing Yi, `AIR` Airport, `AWE` AsiaWorld Expo
- **TCL (Tung Chung Line):** `HOK` Hong Kong, `KOW` Kowloon, `OLY` Olympic, `NAC` Nam Cheong, `LAK` Lai King, `TSY` Tsing Yi, `SUN` Sunny Bay, `TUC` Tung Chung
- **TML (Tuen Ma Line):** `WKS` Wu Kai Sha, `MOS` Ma On Shan, `HEO` Heng On, `TSH` Tai Shui Hang, `SHM` Shek Mun, `CIO` City One, `STW` Sha Tin Wai, `CKT` Che Kung Temple, `TAW` Tai Wai, `HIK` Hin Keng, `DIH` Diamond Hill, `KAT` Kai Tak, `SUW` Sung Wong Toi, `TKW` To Kwa Wan, `HOM` Ho Man Tin, `HUH` Hung Hom, `ETS` East Tsim Sha Tsui, `AUS` Austin, `NAC` Nam Cheong, `MEF` Mei Foo, `TWW` Tsuen Wan West, `KSR` Kam Sheung Road, `YUL` Yuen Long, `LOP` Long Ping, `TIS` Tin Shui Wai, `SIH` Siu Hong, `TUM` Tuen Mun
- **TKL (Tseung Kwan O Line):** `NOP` North Point, `QUB` Quarry Bay, `YAT` Yau Tong, `TIK` Tiu Keng Leng, `TKO` Tseung Kwan O, `LHP` LOHAS Park, `HAH` Hang Hau, `POA` Po Lam
- **EAL (East Rail Line):** `ADM` Admiralty, `EXC` Exhibition Centre, `HUH` Hung Hom, `MKK` Mong Kok East, `KOT` Kowloon Tong, `TAW` Tai Wai, `SHT` Sha Tin, `FOT` Fo Tan, `RAC` Racecourse, `UNI` University, `TAP` Tai Po Market, `TWO` Tai Wo, `FAN` Fanling, `SHS` Sheung Shui, `LOW` Lo Wu, `LMC` Lok Ma Chau
- **SIL (South Island Line):** `ADM` Admiralty, `OCP` Ocean Park, `WCH` Wong Chuk Hang, `LET` Lei Tung, `SOH` South Horizons
- **TWL (Tsuen Wan Line):** `CEN` Central, `ADM` Admiralty, `TST` Tsim Sha Tsui, `JOR` Jordan, `YMT` Yau Ma Tei, `MOK` Mong Kok, `PRE` Prince Edward, `SSP` Sham Shui Po, `CSW` Cheung Sha Wan, `LCK` Lai Chi Kok, `MEF` Mei Foo, `LAK` Lai King, `KWF` Kwai Fong, `KWH` Kwai Hing, `TWH` Tai Wo Hau, `TSW` Tsuen Wan
- **ISL (Island Line):** `KET` Kennedy Town, `HKU` HKU, `SYP` Sai Ying Pun, `SHW` Sheung Wan, `CEN` Central, `ADM` Admiralty, `WAC` Wan Chai, `CAB` Causeway Bay, `TIH` Tin Hau, `FOH` Fortress Hill, `NOP` North Point, `QUB` Quarry Bay, `TAK` Tai Koo, `SWH` Sai Wan Ho, `SKW` Shau Kei Wan, `HFC` Heng Fa Chuen, `CHW` Chai Wan
- **KTL (Kwun Tong Line):** `WHA` Whampoa, `HOM` Ho Man Tin, `YMT` Yau Ma Tei, `MOK` Mong Kok, `PRE` Prince Edward, `SKM` Shek Kip Mei, `KOT` Kowloon Tong, `LOF` Lok Fu, `WTS` Wong Tai Sin, `DIH` Diamond Hill, `CHH` Choi Hung, `KOB` Kowloon Bay, `NTK` Ngau Tau Kok, `KWT` Kwun Tong, `LAT` Lam Tin, `YAT` Yau Tong, `TIK` Tiu Keng Leng
- **DRL (Disneyland Resort Line):** `SUN` Sunny Bay, `DIS` Disneyland Resort

## 2. MTR Light Rail Stations (`station_id`)

| ID | English | 中文 | ID | English | 中文 |
|---:|---|---|---:|---|---|
| `1` | Tuen Mun Ferry Pier | 屯門碼頭 | `330` | Prime View | 景峰 |
| `10` | Melody Garden | 美樂 | `340` | Fung Tei | 鳳地 |
| `15` | Butterfly | 蝴蝶 | `350` | Lam Tei | 藍地 |
| `20` | Light Rail Depot | 輕鐵車廠 | `360` | Nai Wai | 泥圍 |
| `30` | Lung Mun | 龍門 | `370` | Chung Uk Tsuen | 鍾屋村 |
| `40` | Tsing Shan Tsuen | 青山村 | `380` | Hung Shui Kiu | 洪水橋 |
| `50` | Tsing Wun | 青雲 | `390` | Tong Fong Tsuen | 塘坊村 |
| `60` | Kin On | 建安 | `400` | Ping Shan | 屏山 |
| `70` | Ho Tin | 河田 | `425` | Hang Mei Tsuen | 坑尾村 |
| `75` | Choy Yee Bridge | 蔡意橋 | `430` | Tin Shui Wai | 天水圍 |
| `80` | Affluence | 澤豐 | `435` | Tin Tsz | 天慈 |
| `90` | Tuen Mun Hospital | 屯門醫院 | `445` | Tin Yiu | 天耀 |
| `100` | Siu Hong | 兆康 | `448` | Locwood | 樂湖 |
| `110` | Kei Lun | 麒麟 | `450` | Tin Wu | 天湖 |
| `120` | Ching Chung | 青松 | `455` | Ginza | 銀座 |
| `130` | Kin Sang | 建生 | `460` | Tin Shui | 天瑞 |
| `140` | Tin King | 田景 | `468` | Chung Fu | 頌富 |
| `150` | Leung King | 良景 | `480` | Tin Fu | 天富 |
| `160` | San Wai | 新圍 | `490` | Chestwood | 翠湖 |
| `170` | Shek Pai | 石排 | `500` | Tin Wing | 天榮 |
| `180` | Shan King (North) | 山景 (北) | `510` | Tin Yuet | 天悅 |
| `190` | Shan King (South) | 山景 (南) | `520` | Tin Sau | 天秀 |
| `200` | Ming Kum | 鳴琴 | `530` | Wetland Park | 濕地公園 |
| `212` | Tai Hing (North) | 大興 (北) | `540` | Tin Heng | 天恒 |
| `220` | Tai Hing (South) | 大興 (南) | `550` | Tin Yat | 天逸 |
| `230` | Ngan Wai | 銀圍 | `560` | Shui Pin Wai | 水邊圍 |
| `240` | Siu Hei | 兆禧 | `570` | Fung Nin Road | 豐年路 |
| `250` | Hoi Wong Road | 海皇路 | `580` | Hong Lok Road | 康樂路 |
| `260` | Goodview Garden | 豐景園 | `590` | Tai Tong Road | 大棠路 |
| `265` | Siu Lun | 兆麟 | `600` | Yuen Long | 元朗 |
| `270` | On Ting | 安定 | `920` | Sam Shing | 三聖 |
| `275` | Yau Oi | 友愛 | | | |
| `280` | Town Centre | 市中心 | | | |
| `295` | Tuen Mun | 屯門 | | | |
| `300` | Pui To | 杯渡 | | | |
| `310` | Hoh Fuk Tong | 何福堂 | | | |
| `320` | San Hui | 新墟 | | | |

## 3. MTR Bus Routes (`routeName`)

Advisory list from `MTR_BUS_API_Spec_v1.14.pdf` (actual availability depends on time of day):

`506`, `K12`, `K14`, `K17`, `K18`, `K51`, `K51A`, `K52`, `K52A`, `K52P`, `K53`, `K53S`, `K54`, `K54A`, `K58`, `K65`, `K65A`, `K66`, `K68`, `K73`, `K74`, `K75A`, `K75P`, `K75S`, `K76`, `K76S`
