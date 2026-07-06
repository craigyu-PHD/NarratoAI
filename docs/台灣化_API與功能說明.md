# NarratoAI 臺灣化 API 與功能說明

這份文件是給第一次接觸這個專案的人看的快速導引，重點放在「這個網站到底需要哪些 API」、「每個 API 做什麼」、「最少要怎麼設好才跑得起來」，以及「如何把輸出格式調成臺灣常用社群平台」。

## 1. 功能總表

這個專案本質上是「一站式影音生成流程」，不是單一功能工具。典型流程是：

1. 輸入影片主題、腳本或原始影片。
2. 由 LLM 產生影片文案、關鍵詞與分段腳本。
3. 從素材平台抓影片片段。
4. 用 TTS 生成旁白。
5. 自動產生或校正字幕。
6. 合成影片、音訊、字幕與背景音樂。
7. 依照輸出比例匯出到不同平臺格式。

## 2. API 相關說明與教學

### 2.1 這個專案實際會碰到哪些 API

#### A. LLM / 文字與視覺模型

這一層負責：

- 生成影片腳本
- 產生影片關鍵詞
- 分析畫面或劇情
- 生成字幕翻譯與文案修正

專案採用的是 `OpenAI-compatible` 介面，所以可以接的範圍很廣。

官方入口與常見供應商：

- OpenAI: [Platform API Keys](https://platform.openai.com/api-keys)
- DeepSeek: [API Keys](https://platform.deepseek.com/api_keys)
- Gemini: [Google AI Studio](https://aistudio.google.com/)
- SiliconFlow: [Cloud Console](https://cloud.siliconflow.cn/)
- OpenRouter: [API Keys](https://openrouter.ai/settings/keys)
- Moonshot: [API Keys](https://platform.moonshot.cn/console/api-keys)
- Qwen / DashScope: [阿里雲百煉控制台](https://bailian.console.aliyun.com/?tab=model#/api-key)

#### B. 影片素材 API

這一層負責：

- 從素材網站找可用影片片段
- 作為最終影片的畫面來源

官方入口：

- Pexels: [Videos API](https://www.pexels.com/api/)
- Pixabay: [Video API 文件](https://pixabay.com/api/docs/#api_search_videos)

#### C. 影片理解 API

這一層負責：

- 讀影片畫面
- 幫你找高光片段
- 產生更貼畫面的解說腳本

官方入口：

- TwelveLabs: [Developer Portal](https://docs.twelvelabs.io/)

#### D. 網路搜尋 API

這一層負責：

- 在生成短劇、影視解說前先搜尋公開資料
- 補充劇情、角色、背景資訊

官方入口：

- Tavily: [Docs](https://docs.tavily.com/)

#### E. 語音合成 TTS API

這一層負責：

- 把旁白文字轉成語音
- 讓影片有台詞、角色音色或旁白聲

專案支援的引擎包含：

- Edge TTS
- Azure Speech
- Tencent Cloud TTS
- Qwen3 TTS
- Doubao TTS
- SoulVoice
- IndexTTS-1.5
- IndexTTS-2
- OmniVoice

官方入口：

- Edge TTS: [GitHub](https://github.com/rany2/edge-tts)
- Azure Speech: [Speech service documentation](https://learn.microsoft.com/azure/ai-services/speech-service/)
- Tencent Cloud TTS: [語音合成產品頁](https://cloud.tencent.com/product/tts)
- Qwen3 TTS: [阿里雲百煉控制台](https://bailian.console.aliyun.com/?tab=model#/api-key)
- Doubao TTS: [火山引擎豆包產品頁](https://www.volcengine.com/product/doubao)
- IndexTTS: [GitHub](https://github.com/index-tts/index-tts)
- OmniVoice: [GitHub](https://github.com/k2-fsa/OmniVoice)

> SoulVoice 在這個專案裡是以自訂服務方式串接，若你是自己部署，請直接使用你自己的服務網址，專案沒有固定的官方公開入口可依賴。

#### F. 語音轉文字 ASR / 字幕轉錄 API

這一層負責：

- 把影片音訊轉成字幕
- 自動建立 SRT
- 在最終合成後補字幕

專案支援的引擎包含：

- FunASR 本地版
- FireRedASR 本地版
- 阿里百煉線上 fun-asr

官方入口：

- FunASR: [GitHub](https://github.com/modelscope/FunASR)
- FireRedASR: 以專案設定中的本地服務地址為準
- 阿里百煉 fun-asr: [阿里雲百煉控制台](https://bailian.console.aliyun.com/?tab=model#/api-key)

### 2.2 每一個 API 的用途與使用方法

#### LLM 類

- 功能：生成腳本、關鍵詞、摘要、翻譯、畫面分析說明。
- 使用方法：在 Web UI 的 `基礎設定` 裡填入模型供應商、模型名稱、API Key、Base URL。
- 注意：
  - 如果是 `OpenAI-compatible` 端點，必須確認它真的支援 `/v1/chat/completions` 類型介面。
  - 不是所有供應商都能互通，只有「相容的那一層」可以直接替換。

#### 影片素材類

- 功能：抓取可用影片片段。
- 使用方法：在基礎設定中填 `Pexels API Key` 或 `Pixabay API Key`。
- 注意：
  - Pexels 是預設推薦。
  - 若 Pexels 不可用，可改用 Pixabay。
  - 這兩個都是素材來源，不是文字模型。

#### TwelveLabs 類

- 功能：直接理解影片內容。
- 使用方法：填 TwelveLabs API Key，並把影片理解提供者切到 TwelveLabs。
- 注意：
  - 比較適合你有原始影片、想讓 AI 自動看畫面時使用。
  - 不需要時可以維持預設的 OpenAI-compatible 視覺模型。

#### Tavily 類

- 功能：搜尋公開網頁資料，幫短劇或影視內容補脈絡。
- 使用方法：填入 Tavily API Key 後，在需要網搜的模式中啟用。
- 注意：
  - 沒有 Tavily 時，某些需要網搜的功能會失效。

#### TTS 類

- 功能：把旁白文字變成語音。
- 使用方法：
  - 選引擎。
  - 依照引擎填 API Key、Region、Voice Name 或本地服務 URL。
  - 若是本地引擎，先啟動該服務再回到 Web UI。
- 注意：
  - Edge TTS 最容易先跑起來，因為不需要你自己申請金鑰。
  - Azure / Tencent / Qwen / Doubao 通常需要雲端帳號與金鑰。
  - IndexTTS / OmniVoice / SoulVoice 類型多半是本地或私有部署，部署成本最高，但彈性也最大。

#### ASR 類

- 功能：把音訊轉成字幕。
- 使用方法：
  - 本地 FunASR / FireRedASR 要先起服務。
  - 線上 fun-asr 則填阿里百煉金鑰。
- 注意：
  - 本地版最適合在意資料不外流的使用者。
  - 線上版最省部署時間，但依賴雲端服務。

### 2.3 替代方案與免費試用

如果你只是想先驗證流程，建議的低門檻組合是：

- LLM：Gemini、DeepSeek、SiliconFlow、OpenRouter 的 OpenAI-compatible 方案
- 影片素材：Pexels 或 Pixabay
- TTS：Edge TTS
- ASR：本地 FunASR / FireRedASR

實務上可替代性如下：

- `LLM 類`：最容易替代，只要介面相容，很多家都能接。
- `影片素材類`：Pexels / Pixabay 只能用各自的 API，不是任意素材站都能直接接。
- `TTS 類`：不能亂換，因為每家 API 格式、參數、音色名稱都不同。
- `ASR 類`：一樣要看實際服務格式，通常是專用適配，不是任意 API。

結論：

- 不是任何 API 都可以直接串。
- 只有 `OpenAI-compatible` 的 LLM 層最通用。
- 其他功能層大多需要專門適配。

### 2.4 基礎設定教學

#### 最小可跑設定

如果你只是想先跑起來，建議先只準備這些：

1. 一組 LLM API Key
2. 一個影片素材來源 API Key
3. 一個 TTS 引擎
4. `ffmpeg`

#### 設定步驟

1. 複製範本設定檔。

```bash
cp config.example.toml config.toml
```

2. 打開 Web UI，把語言切到 `繁體中文（臺灣）`。

3. 在 `基礎設定` 裡先設定：

- `Vision Model Provider`
- `LLM Provider`
- `Vision API Key`
- `Text API Key`
- `Base URL`
- `Model Name`

4. 設定影片素材來源：

- 優先填 `Pexels API Key`
- 若 Pexels 不可用，再填 `Pixabay API Key`

5. 設定旁白引擎：

- 想先快跑，選 `Edge TTS`
- 想用雲端穩定服務，選 `Azure`、`Tencent`、`Qwen`、`Doubao`
- 想完全本地化，選 `IndexTTS`、`IndexTTS-2`、`OmniVoice`、`FunASR`

6. 設定影片輸出比例：

- 先選 `社群平台格式預設`
- 再依需求選 `YouTube Shorts`、`Instagram Reels`、`Facebook Reels`、`Threads`

7. 儲存設定，重新整理頁面。

8. 先用短腳本或簡單主題跑一次，確認：

- 文案能生成
- 語音能合成
- 字幕能產生
- 影片能合成

## 3. 影片製作功能解析

### 3.1 運作邏輯

這個網站不是單純「貼文字出影片」而已，它實際是分段流水線：

1. 先決定素材來源與生成模式。
2. LLM 先產出腳本、關鍵詞或段落規劃。
3. 視需求從網路或影片來源抓畫面。
4. TTS 產生旁白。
5. ASR 或字幕模組建立字幕。
6. 影片、旁白、字幕與背景音樂合成。
7. 最後輸出成指定比例的成片。

### 3.2 具體操作方法

#### A. 先做一支最簡單的影片

1. 輸入主題。
2. 選一個可用的 LLM。
3. 生成影片文案。
4. 檢查文案後再按生成。
5. 等待 TTS、字幕與影片合成完成。

#### B. 若你有原始影片

1. 載入影片。
2. 讓系統分析畫面或劇情。
3. 產出旁白腳本。
4. 生成字幕。
5. 合成新的成片。

#### C. 若你要做短影音

1. 把輸出比例設成 `9:16`。
2. 選擇社群平台預設。
3. 旁白盡量短句化。
4. 字幕避免貼邊。
5. 完成後再上傳到 Shorts、Reels、Facebook 或 Threads。

## 4. 社交平臺格式優化

目前已把網站設定改成臺灣常用的社群平台優先。建議值如下：

| 平臺 | 建議比例 | 建議畫質 | 備註 |
| --- | --- | --- | --- |
| YouTube Shorts | 9:16 | 1080p | 官方最適合直式短影音 |
| Instagram Reels | 9:16 | 1080p | 以全螢幕直式影片為主 |
| Facebook Reels | 9:16 | 1080p | 與 Reels/Stories 相近 |
| Threads | 9:16 | 1080p | 這裡以可用性優先做推薦；若是圖文型內容，可再手動改成 1:1 或 4:5 |

## 5. 使用限制

這套系統的限制主要不是 UI，而是外部服務：

- 很多 API 需要付費或額度管理。
- 本地 TTS / ASR 需要額外部署服務。
- 不同供應商的模型名、音色名、參數格式都不一樣。
- Threads 的影片格式沒有像 Shorts 那樣單一官方固定值，因此這裡是實務建議，不是硬性官方規格。

## 6. 建議的起步組合

如果你只是想先研究「一站式影音」的可行性，我建議先從這組開始：

- LLM: Gemini 或 DeepSeek
- 素材: Pexels
- TTS: Edge TTS
- ASR: 先不開，或用本地 FunASR
- 輸出: 9:16 / 1080p

這樣可以先把流程跑通，再逐步替換成更符合你需求的供應商或本地服務。
