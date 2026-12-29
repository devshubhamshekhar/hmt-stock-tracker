import os
import json
import urllib.request
import urllib.parse

def configured():
    channels=[]
    if os.getenv("TELEGRAM_BOT_TOKEN") and os.getenv("TELEGRAM_CHAT_ID"): channels.append("telegram")
    if os.getenv("WHATSAPP_PHONE") and os.getenv("WHATSAPP_API_KEY"): channels.append("whatsapp")
    return channels

def send(channel, text):
    if channel=="telegram":
        url="https://api.telegram.org/bot"+os.environ["TELEGRAM_BOT_TOKEN"]+"/sendMessage"
        request=urllib.request.Request(url,data=json.dumps({"chat_id":os.environ["TELEGRAM_CHAT_ID"],"text":text,"disable_web_page_preview":True}).encode(),headers={"Content-Type":"application/json"})
    elif channel=="whatsapp":
        params=urllib.parse.urlencode({"phone":os.environ["WHATSAPP_PHONE"],"apikey":os.environ["WHATSAPP_API_KEY"],"text":text})
        request=urllib.request.Request("https://api.callmebot.com/whatsapp.php?"+params)
    else: raise ValueError("Unknown provider")
    with urllib.request.urlopen(request,timeout=25) as res:
        body=res.read().decode(errors="replace")
        if channel=="telegram" and not json.loads(body).get("ok"): raise RuntimeError("Telegram rejected")
        if channel=="whatsapp" and ("error" in body.lower() or "not authorized" in body.lower()): raise RuntimeError("WhatsApp rejected")
