<div align="center">
<h1 align="center">一站式影音工作台</h1>
<h3 align="center">臺灣繁中版的一站式影音研究與製作介面</h3>

<p align="center">
  以繁體中文介面、臺灣常用社群平台格式與可擴充的 API 架構為核心。
</p>

<p align="center">
  <a href="https://share.streamlit.io/">Streamlit Community Cloud</a> ·
  <a href="https://github.com/craigyu-PHD/NarratoAI">GitHub 倉庫</a>
</p>
</div>

## 這個專案在做什麼

這是一個以 Streamlit 為前端的一站式影音工作台，主要用來把「影片主題、文案、配音、字幕、剪輯、成片」串成一個可操作的流程。

目前這個臺灣版會優先朝下面方向整理：

- 全介面繁體中文化
- 以臺灣常用語彙與說明方式呈現
- 預設輸出格式偏向 YouTube Shorts、Instagram Reels、Facebook Reels、Threads
- 預設語音與字幕流程以中文使用情境為主
- 保留可調整的 API 與模型架構，方便後續擴充

## 主要功能

- 影片主題輸入與解說指令碼生成
- 影片片段裁切與合成
- 語音合成與語音預覽
- 字幕生成、遮罩與燒錄
- 社群平台格式預設
- 剪映草稿匯出
- API 供應商與模型參數設定

## 安裝與上手

### 本機執行

```bash
git clone https://github.com/craigyu-PHD/NarratoAI.git
cd NarratoAI
cp config.example.toml config.toml
uv sync
uv run streamlit run webui.py --server.maxUploadSize=2048
```

### Streamlit Community Cloud

1. 把這個 GitHub 倉庫連到 Streamlit Community Cloud
2. 設定入口檔案為 `webui.py`
3. 在 Cloud 中補好必要的環境變數與 API Key
4. 重新部署

## 你需要先準備的東西

- 一個 GitHub 帳號
- 一個 Streamlit Community Cloud 帳號
- 至少一組可用的 LLM API
- 視需求準備文字轉語音與素材來源 API

## 目前的使用限制

- 這不是一個「完全免設定就能直接出片」的產品
- 影片生成、配音、字幕與素材抓取都可能依賴外部 API
- 若 API 金鑰、Base URL 或模型名稱填錯，部分功能會無法使用
- Streamlit Community Cloud 適合展示與研究，不適合高負載正式營運

## 臺灣版重點

- 繁體中文介面
- 繁中習慣用語
- 社群平台格式改成臺灣常用輸出
- 優先保留 YouTube Shorts、Instagram、Facebook、Threads 的影片比例設定

## 授權與來源

本專案基於原始 NarratoAI 專案重整與在地化修改，後續會持續依照臺灣使用情境調整。

