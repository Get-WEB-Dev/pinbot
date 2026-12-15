import os, urllib.parse, webbrowser, requests
from http.server import BaseHTTPRequestHandler, HTTPServer
import pinterest as pin

REDIRECT = "http://localhost:8080/callback"
SCOPES = "boards:read,pins:read,pins:write"
code_box = {}

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        code_box["code"] = q.get("code", [None])[0]
        self.send_response(200); self.end_headers()
        self.wfile.write(b"Done. You can close this tab.")
    def log_message(self, *a): pass

url = ("https://www.pinterest.com/oauth/?" + urllib.parse.urlencode({
    "client_id": pin.APP_ID, "redirect_uri": REDIRECT, "response_type": "code",
    "scope": SCOPES, "state": "pinbot"}))
print("Opening browser...")
webbrowser.open(url)
HTTPServer(("localhost", 8080), H).handle_request()

r = requests.post(f"{pin.API}/oauth/token", headers={"Authorization": pin._basic()},
                  data={"grant_type": "authorization_code", "code": code_box["code"],
                        "redirect_uri": REDIRECT}, timeout=30)
print(r.status_code, r.text[:200])
r.raise_for_status()
pin.save_tokens(r.json())
print("Tokens saved (encrypted) in Supabase.")