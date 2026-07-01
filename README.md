# LINE 群組自動翻譯機器人

這是一個可以加入 LINE 群組的自動翻譯機器人，專為跨國交流設計，支援中文、印尼文、越南文與英文互譯。

## 🤖 翻譯邏輯
1. **自動偵測語言**：機器人會自動偵測使用者傳送的訊息語言。
2. **外文轉中文**：偵測到印尼文、越南文或英文時，自動翻譯成**繁體中文**。
3. **中文轉外文**：偵測到中文時，機器人會：
   - **第一次**：彈出選單，詢問您要將中文翻譯成哪種語言（印尼文、越南文、英文）。
   - **之後**：記住您的選擇，自動將您的中文訊息翻譯成該語言（每位使用者獨立記憶）。

---

## 🚀 部署教學 (完全免費方案)

要讓機器人 24 小時運作，我們需要兩個步驟：
1. 在 LINE Developers 建立機器人帳號
2. 將程式碼部署到免費的雲端伺服器 (Render)

### 第一步：申請 LINE 機器人帳號

1. 前往 [LINE Developers 控制台](https://developers.line.biz/console/)，使用您的 LINE 帳號登入。
2. 點擊 **Create a new provider**，輸入名稱（例如：`MyTranslatorBot`）。
3. 建立後，點擊 **Create a Messaging API channel**。
4. 填寫機器人基本資料：
   - **Channel name**：機器人名稱（例如：自動翻譯小幫手）
   - **Channel description**：機器人簡介
   - **Category / Subcategory**：隨便選一個類別
   - 勾選同意條款後點擊 **Create**。
5. 建立完成後，進入您的 Channel 設定：
   - 在 **Basic settings** 分頁，滑到最下面找到 **Channel secret**，點擊 Issue 並**複製保存起來**。
   - 在 **Messaging API** 分頁，滑到最下面找到 **Channel access token**，點擊 Issue 並**複製保存起來**。
   - 同樣在 **Messaging API** 分頁，找到 **Auto-reply messages**，點擊 Edit 關閉自動回覆功能（設為 Disabled）。
   - 確保 **Allow bot to join group chats** 設為 **Enabled**（這樣才能把機器人加入群組）。

### 第二步：部署到 Render (免費伺服器)

1. 將我提供的所有檔案（`app.py`, `requirements.txt`, `Procfile`, `runtime.txt`）上傳到您的 GitHub 儲存庫。
2. 前往 [Render](https://render.com/) 註冊一個免費帳號（建議使用 GitHub 登入）。
3. 登入後，點擊右上角的 **New**，選擇 **Web Service**。
4. 選擇 **Build and deploy from a Git repository**，連接您的 GitHub 帳號並選擇剛剛建立的儲存庫。
5. 設定 Web Service：
   - **Name**：自訂名稱（例如：`line-translator-bot`）
   - **Region**：選擇 `Singapore` 或 `Oregon`
   - **Branch**：`main` 或 `master`
   - **Runtime**：`Python 3`
   - **Build Command**：`pip install -r requirements.txt`
   - **Start Command**：`gunicorn app:app`
   - **Instance Type**：選擇 `Free` (免費方案)
6. 滑到下方的 **Environment Variables** (環境變數)，點擊 **Add Environment Variable**，新增兩個變數：
   - `LINE_CHANNEL_ACCESS_TOKEN`：填入第一步複製的 Token
   - `LINE_CHANNEL_SECRET`：填入第一步複製的 Secret
7. 點擊最下方的 **Create Web Service**。
8. 等待部署完成（約需 3-5 分鐘），當狀態顯示 `Live` 時，複製左上角的 **網址 (URL)**（例如：`https://line-translator-bot.onrender.com`）。

### 第三步：設定 Webhook 串接

1. 回到 [LINE Developers 控制台](https://developers.line.biz/console/)，進入您的機器人設定。
2. 切換到 **Messaging API** 分頁。
3. 找到 **Webhook settings**，點擊 Edit。
4. 在 **Webhook URL** 填入：`您剛剛複製的Render網址/callback`
   - 例如：`https://line-translator-bot.onrender.com/callback`
5. 點擊 **Update**，然後點擊 **Verify** 測試是否成功（如果顯示 Success 就代表串接成功！）。
6. 最後，確保 **Use webhook** 的開關是開啟的。

---

## 📱 開始使用

1. 在 LINE Developers 的 **Messaging API** 分頁，掃描 QR Code 將機器人加入好友。
2. 將機器人邀請進您的 LINE 群組。
3. 開始聊天測試翻譯功能！
