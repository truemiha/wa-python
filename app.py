from flask import Flask, request, jsonify
import requests
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)

# === CONFIGURATION ===
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")
ACCESS_TOKEN = os.getenv("ACCESS_TOKEN")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")

# Chatbot endpoint
CHATBOT_URL = os.getenv("CHATBOT_URL")
CHATBOT_API_KEY = os.getenv("CHATBOT_API_KEY")

# === VERIFY WEBHOOK (Meta setup) ===
@app.route("/webhook", methods=["GET"])
def verify_webhook():
    verify_token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if verify_token == VERIFY_TOKEN:
        return challenge
    return "Verification token mismatch", 403


# === RECEIVE MESSAGE FROM WHATSAPP === 
@app.route("/webhook", methods=["POST"])
def receive_message():
    data = request.get_json()
    print("Incoming webhook:", data)

    if data.get("entry"):
        for entry in data["entry"]:
            for change in entry.get("changes", []):
                value = change.get("value", {})
                messages = value.get("messages", [])
                if messages:
                    message = messages[0]
                    sender_id = message.get("from")
                    msg_text = message.get("text", {}).get("body", "")

                    if msg_text:
                        chatbot_reply = call_chatbot_api(sender_id, msg_text)
                        send_whatsapp_message(sender_id, chatbot_reply)

    return jsonify({"status": "received"}), 200


# === CALL CHATBOT API ===
def call_chatbot_api(sender_id, user_message):
    try:
        payload = {
            "platform_unique_id": sender_id,
            "query": user_message,
            "conversation_id": "",
            "platform": "whatsapp"
        }
        headers = {
            "X-API-Key": CHATBOT_API_KEY,
            "Content-Type": "application/json"
        }

        response = requests.post(CHATBOT_URL, json=payload, headers=headers, timeout=15)
        print("Chatbot API response:", response.status_code, response.text)

        if response.status_code == 200:
            data = response.json()
            # adapt field name to your chatbot response structure
            return data.get("answer") or data.get("message") or "✅ Received, but no reply field found."
        else:
            return "⚠️ Chatbot service unavailable."
    except Exception as e:
        print("Chatbot exception:", e)
        return "⚠️ Error connecting to chatbot."


# === SEND MESSAGE TO WHATSAPP ===
def send_whatsapp_message(to, message):
    url = f"https://graph.facebook.com/v24.0/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": message}
    }

    response = requests.post(url, headers=headers, json=payload)
    print("WhatsApp API response:", response.status_code, response.text)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)