import os, requests

TOPIC = os.getenv("NTFY_TOPIC")
DASH = os.getenv("DASHBOARD_URL", "")

def _send(title, message, click=None, attach=None, priority="default"):
    if not TOPIC:
        return
    headers = {"Title": title.encode("utf-8"), "Priority": priority}
    if click:
        headers["Click"] = click
    if attach:
        headers["Attach"] = attach
    requests.post(f"https://ntfy.sh/{TOPIC}", data=message.encode("utf-8"),
                  headers=headers, timeout=30)

def alert(text):
    _send("Pinbot alert", text, click=DASH or None, priority="high")

def preview(pin):
    flag = "HIGH RISK: check carefully" if pin["risk"] == "high" else "low risk"
    _send(f"Pin #{pin['id']} needs approval ({flag})",
          f"{pin['pin_title']}\n\n{pin['pin_description']}",
          click=DASH or None, attach=pin["image_url"])