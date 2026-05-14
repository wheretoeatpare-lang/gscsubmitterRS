import os
import json
import requests
import xml.etree.ElementTree as ET
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

# ── Load credentials from environment variables ──────────────────────────────
CLIENT_ID     = os.environ["GOOGLE_CLIENT_ID"]
CLIENT_SECRET = os.environ["GOOGLE_CLIENT_SECRET"]
REFRESH_TOKEN = os.environ["GOOGLE_REFRESH_TOKEN"]
SITE_URL      = os.environ.get("SITE_URL", "https://ranksorcery.com")
SITEMAP_URL   = os.environ.get("SITEMAP_URL", "https://ranksorcery.com/sitemap.xml")

# ── Build OAuth credentials ───────────────────────────────────────────────────
creds = Credentials(
    token=None,
    refresh_token=REFRESH_TOKEN,
    client_id=CLIENT_ID,
    client_secret=CLIENT_SECRET,
    token_uri="https://oauth2.googleapis.com/token",
    scopes=["https://www.googleapis.com/auth/webmasters"]
)

# Refresh access token
creds.refresh(Request())
print("✅ Authenticated successfully!")

# ── Fetch URLs from sitemap ───────────────────────────────────────────────────
print(f"\n📡 Fetching sitemap: {SITEMAP_URL}")
resp = requests.get(SITEMAP_URL, timeout=10)
resp.raise_for_status()

root = ET.fromstring(resp.content)
ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
urls = [loc.text.strip() for loc in root.findall(".//sm:loc", ns)]

if not urls:
    # Try without namespace
    urls = [loc.text.strip() for loc in root.findall(".//loc")]

print(f"🔗 Found {len(urls)} URLs in sitemap\n")

# ── Submit each URL via URL Inspection API ────────────────────────────────────
api_url = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"
headers = {
    "Authorization": f"Bearer {creds.token}",
    "Content-Type": "application/json"
}

success = 0
failed  = 0

for url in urls:
    body = {
        "inspectionUrl": url,
        "siteUrl": SITE_URL,
        "languageCode": "en-US"
    }
    r = requests.post(api_url, headers=headers, json=body, timeout=10)

    if r.status_code == 200:
        data = r.json()
        verdict = data.get("inspectionResult", {}).get("indexStatusResult", {}).get("verdict", "UNKNOWN")
        print(f"  ✅ {url}  →  {verdict}")
        success += 1
    else:
        print(f"  ❌ {url}  →  {r.status_code}: {r.text[:120]}")
        failed += 1

print(f"\n{'='*50}")
print(f"✅ Success: {success}  |  ❌ Failed: {failed}")
