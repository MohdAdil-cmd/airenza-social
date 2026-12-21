"""Publish what make.py created.

post: published to Instagram automatically through the official API, then a Telegram alert.
reel: sent to Telegram with the caption, so the owner can add trending music in the Instagram app and post it.
"""
import json, os, sys, time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAPH = "https://graph.facebook.com/" + os.environ.get("GRAPH_VERSION", "v23.0")
IG_ID = os.environ.get("IG_USER_ID", "17841438863671266")
REPO = os.environ.get("GITHUB_REPOSITORY", "")
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")


def tg(method, data=None, files=None):
    tok, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not tok or not chat:
        print("Telegram not set")
        return None
    data = dict(data or {}, chat_id=chat)
    r = requests.post(f"https://api.telegram.org/bot{tok}/{method}", data=data, files=files, timeout=120)
    print("telegram", method, r.status_code)
    return r


def fail(msg):
    tg("sendMessage", {"text": "Instagram automation problem: " + msg})
    sys.exit(msg)


def publish_post(o):
    token = os.environ.get("IG_TOKEN")
    if not token:
        fail("IG_TOKEN secret is missing")
    url = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/{o['file']}"
    for _ in range(10):  # wait until the committed image is reachable
        if requests.head(url, timeout=30).status_code == 200:
            break
        time.sleep(6)
    text = o["caption"] + "\n.\n.\n" + o["hashtags"]
    r = requests.post(f"{GRAPH}/{IG_ID}/media", data={"image_url": url, "caption": text, "access_token": token}, timeout=120)
    if r.status_code != 200:
        fail("create media failed: " + r.text[:300])
    cid = r.json()["id"]
    for _ in range(20):
        s = requests.get(f"{GRAPH}/{cid}", params={"fields": "status_code", "access_token": token}, timeout=60).json()
        if s.get("status_code") == "FINISHED":
            break
        if s.get("status_code") == "ERROR":
            fail("Instagram could not process the image")
        time.sleep(5)
    r = requests.post(f"{GRAPH}/{IG_ID}/media_publish", data={"creation_id": cid, "access_token": token}, timeout=120)
    if r.status_code != 200:
        fail("publish failed: " + r.text[:300])
    mid = r.json()["id"]
    link = requests.get(f"{GRAPH}/{mid}", params={"fields": "permalink", "access_token": token}, timeout=60).json().get("permalink", "")
    with open(os.path.join(ROOT, o["file"]), "rb") as f:
        tg("sendPhoto", {"caption": f"✅ Posted on Instagram: {o['headline']}\n{link}"[:1000]}, {"photo": f})


def send_reel(o):
    with open(os.path.join(ROOT, o["file"]), "rb") as f:
        tg("sendVideo", {"caption": f"🎬 New reel ready: {o['headline']}\n\nSave this video, open Instagram, add a trending song and post it. Caption below 👇", "supports_streaming": "true"}, {"video": f})
    tg("sendMessage", {"text": o["caption"] + "\n.\n.\n" + o["hashtags"]})


if __name__ == "__main__":
    o = json.load(open(os.path.join(ROOT, "out.json")))
    publish_post(o) if o["kind"] == "post" else send_reel(o)
