
import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET")
BASE_URL = "https://api.telegram.org/bot" + str(BOT_TOKEN)

history = {}

def telegram_send(chat_id, text):
    requests.post(
        BASE_URL + "/sendMessage",
        json={"chat_id": chat_id, "text": text},
        timeout=30
    )

def ask_ai(chat_id, message):
    messages = [
        {
            "role": "system",
            "content": (
                "You are MUBA ChatGPT Assistant. "
                "Help users in Amharic and English. "
                "Be friendly, clear and helpful."
            )
        }
    ]

    old = history.get(chat_id, [])
    messages.extend(old[-10:])
    messages.append({"role": "user", "content": message})

    response = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={
            "Authorization": "Bearer " + OPENAI_API_KEY,
            "Content-Type": "application/json"
        },
        json={
            "model": "gpt-4o-mini",
            "messages": messages,
            "max_tokens": 700
        },
        timeout=60
    )

    response.raise_for_status()
    answer = response.json()["choices"][0]["message"]["content"]

    history[chat_id] = (
        old + [
            {"role": "user", "content": message},
            {"role": "assistant", "content": answer}
        ]
    )[-20:]

    return answer

@app.route("/")
def home():
    return "MUBA Telegram Bot is running!"

@app.route("/telegram", methods=["POST"])
def webhook():
    if request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token"
    ) != WEBHOOK_SECRET:
        return "Unauthorized", 401

    update = request.get_json(silent=True) or {}
    message = update.get("message", {})
    chat = message.get("chat", {})
    chat_id = chat.get("id")
    text = message.get("text", "")

    if not chat_id or not text:
        return jsonify({"ok": True})

    try:
        if text == "/start":
            telegram_send(
                chat_id,
                "ሰላም! 👋 እኔ MUBA ChatGPT Assistant ነኝ። ጥያቄህን ጻፍልኝ!"
            )
        else:
            answer = ask_ai(chat_id, text)
            telegram_send(chat_id, answer)

    except Exception:
        telegram_send(
            chat_id,
            "ይቅርታ፣ ችግር ተፈጥሯል። እባክህ ቆይተህ ሞክር።"
        )

    return jsonify({"ok": True})

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
