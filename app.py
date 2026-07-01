"""
LINE 群組翻譯機器人
支援語言：中文（繁體）、印尼文、越南文、英文

翻譯邏輯：
- 偵測到印尼文 / 越南文 / 英文 → 自動翻譯成中文
- 偵測到中文 → 詢問使用者要翻譯成哪種語言（每位使用者設定獨立記憶）
"""

import os
import json
import logging
from flask import Flask, request, abort
from linebot.v3 import WebhookHandler
from linebot.v3.exceptions import InvalidSignatureError
from linebot.v3.messaging import (
    Configuration,
    ApiClient,
    MessagingApi,
    ReplyMessageRequest,
    TextMessage,
    QuickReply,
    QuickReplyItem,
    MessageAction,
)
from linebot.v3.webhooks import MessageEvent, TextMessageContent
from googletrans import Translator

# ─── 環境變數 ─────────────────────────────────────────────────────────────────
CHANNEL_ACCESS_TOKEN = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN", "")
CHANNEL_SECRET = os.environ.get("LINE_CHANNEL_SECRET", "")

# ─── 初始化 ───────────────────────────────────────────────────────────────────
app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

configuration = Configuration(access_token=CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(CHANNEL_SECRET)
translator = Translator()

# ─── 使用者設定儲存（記憶每位使用者的目標語言）─────────────────────────────────
# 格式：{ user_id: "id" | "vi" | "en" }
user_target_lang: dict[str, str] = {}

# 等待設定的使用者集合（已詢問但尚未回覆）
pending_setup: set[str] = set()

# ─── 語言設定 ─────────────────────────────────────────────────────────────────
LANG_NAMES = {
    "id": "印尼文",
    "vi": "越南文",
    "en": "英文",
    "zh-tw": "繁體中文",
    "zh-cn": "簡體中文",
    "zh": "中文",
}

# 翻譯目標語言選項（供 Quick Reply 使用）
TARGET_LANG_OPTIONS = [
    ("印尼文 🇮🇩", "id"),
    ("越南文 🇻🇳", "vi"),
    ("英文 🇬🇧", "en"),
]

# 偵測為「中文」的語言代碼集合
CHINESE_LANG_CODES = {"zh-tw", "zh-cn", "zh", "zh-TW", "zh-CN"}

# 偵測為「需翻譯成中文」的語言代碼集合
AUTO_TO_CHINESE_CODES = {"id", "vi", "en"}

# Quick Reply 選項的觸發文字（使用者點選後送出的文字）
QUICK_REPLY_TRIGGERS = {
    "設定翻譯：印尼文": "id",
    "設定翻譯：越南文": "vi",
    "設定翻譯：英文": "en",
}


# ─── 工具函式 ─────────────────────────────────────────────────────────────────

def detect_language(text: str) -> str:
    """偵測文字語言，回傳語言代碼（小寫）"""
    try:
        detected = translator.detect(text)
        return detected.lang.lower() if detected and detected.lang else "unknown"
    except Exception as e:
        logger.error(f"語言偵測失敗: {e}")
        return "unknown"


def translate_text(text: str, dest: str, src: str = "auto") -> str:
    """翻譯文字，回傳翻譯結果字串"""
    try:
        result = translator.translate(text, dest=dest, src=src)
        return result.text
    except Exception as e:
        logger.error(f"翻譯失敗: {e}")
        return f"⚠️ 翻譯失敗，請稍後再試。\n錯誤：{e}"


def is_chinese(lang_code: str) -> bool:
    """判斷語言代碼是否為中文"""
    return lang_code in CHINESE_LANG_CODES or lang_code.startswith("zh")


def build_quick_reply_for_lang_setup() -> QuickReply:
    """建立語言設定的 Quick Reply 選單"""
    items = []
    for label, _ in TARGET_LANG_OPTIONS:
        trigger_text = f"設定翻譯：{label.split()[0]}"  # 例：「設定翻譯：印尼文」
        items.append(
            QuickReplyItem(
                action=MessageAction(label=label, text=trigger_text)
            )
        )
    return QuickReply(items=items)


def get_lang_display(lang_code: str) -> str:
    """取得語言的顯示名稱"""
    return LANG_NAMES.get(lang_code, lang_code)


# ─── Webhook 路由 ─────────────────────────────────────────────────────────────

@app.route("/callback", methods=["POST"])
def callback():
    signature = request.headers.get("X-Line-Signature", "")
    body = request.get_data(as_text=True)
    logger.info(f"Request body: {body}")

    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        logger.warning("Invalid signature.")
        abort(400)

    return "OK"


# ─── 訊息事件處理 ─────────────────────────────────────────────────────────────

@handler.add(MessageEvent, message=TextMessageContent)
def handle_message(event: MessageEvent):
    user_id = event.source.user_id
    text = event.message.text.strip()

    with ApiClient(configuration) as api_client:
        line_bot_api = MessagingApi(api_client)

        # ── 1. 處理 Quick Reply 回覆（語言設定）────────────────────────────
        if text in QUICK_REPLY_TRIGGERS:
            selected_lang = QUICK_REPLY_TRIGGERS[text]
            user_target_lang[user_id] = selected_lang
            pending_setup.discard(user_id)
            lang_name = get_lang_display(selected_lang)
            reply = TextMessage(
                text=f"✅ 設定完成！您的中文訊息將自動翻譯成【{lang_name}】。\n\n"
                     f"如需更改，請再次傳送中文訊息即可重新設定。"
            )
            line_bot_api.reply_message(
                ReplyMessageRequest(reply_token=event.reply_token, messages=[reply])
            )
            return

        # ── 2. 偵測語言 ──────────────────────────────────────────────────
        detected_lang = detect_language(text)
        logger.info(f"使用者 {user_id} 傳送訊息，偵測語言：{detected_lang}，內容：{text[:50]}")

        # ── 3. 非中文語言 → 翻譯成中文 ───────────────────────────────────
        if not is_chinese(detected_lang):
            # 只處理支援的語言（印尼文、越南文、英文），其他語言也嘗試翻譯
            translated = translate_text(text, dest="zh-tw", src=detected_lang)
            src_lang_name = get_lang_display(detected_lang)
            reply = TextMessage(
                text=f"🌐 [{src_lang_name} → 繁體中文]\n\n{translated}"
            )
            line_bot_api.reply_message(
                ReplyMessageRequest(reply_token=event.reply_token, messages=[reply])
            )
            return

        # ── 4. 中文訊息處理 ───────────────────────────────────────────────
        if is_chinese(detected_lang):
            # 4a. 已有設定目標語言 → 直接翻譯
            if user_id in user_target_lang:
                target = user_target_lang[user_id]
                translated = translate_text(text, dest=target, src="zh-tw")
                target_lang_name = get_lang_display(target)
                reply = TextMessage(
                    text=f"🌐 [繁體中文 → {target_lang_name}]\n\n{translated}"
                )
                line_bot_api.reply_message(
                    ReplyMessageRequest(reply_token=event.reply_token, messages=[reply])
                )
                return

            # 4b. 尚未設定目標語言 → 詢問使用者
            if user_id not in pending_setup:
                pending_setup.add(user_id)
                quick_reply = build_quick_reply_for_lang_setup()
                reply = TextMessage(
                    text="👋 您好！請選擇要將中文翻譯成哪種語言：\n\n"
                         "（設定後，您的中文訊息將自動翻譯，下次無需重新設定）",
                    quick_reply=quick_reply,
                )
                line_bot_api.reply_message(
                    ReplyMessageRequest(reply_token=event.reply_token, messages=[reply])
                )
            return


# ─── 健康檢查 ─────────────────────────────────────────────────────────────────

@app.route("/", methods=["GET"])
def health_check():
    return "LINE 翻譯機器人運作中 ✅", 200


# ─── 啟動 ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
