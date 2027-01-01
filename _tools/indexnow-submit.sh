#!/usr/bin/env bash
# Submit every sitemap URL to IndexNow (Bing, Yandex, etc.) so they re-crawl fast.
# Run after deploying content changes. Requires the key file to be live at the site root.
set -euo pipefail

HOST="tomich.co"
KEY="9464d07d521c4f79ad309edf9c1541e8"
SITEMAP="https://${HOST}/sitemap.xml"

urls=$(curl -fsSL "$SITEMAP" | grep -oP '(?<=<loc>).*?(?=</loc>)')
count=$(printf '%s\n' "$urls" | grep -c . || true)
echo "Submitting ${count} URLs to IndexNow..."

url_json=$(printf '%s\n' "$urls" | sed 's/.*/"&"/' | paste -sd, -)
payload=$(cat <<JSON
{"host":"${HOST}","key":"${KEY}","keyLocation":"https://${HOST}/${KEY}.txt","urlList":[${url_json}]}
JSON
)

http_code=$(curl -s -o /tmp/indexnow_resp.txt -w '%{http_code}' \
  -X POST "https://api.indexnow.org/indexnow" \
  -H "Content-Type: application/json; charset=utf-8" \
  --data "$payload")

echo "IndexNow responded: HTTP ${http_code}"
# 200 or 202 = accepted. 403 = key file not found/valid at site root. 422 = URL/host mismatch.
cat /tmp/indexnow_resp.txt 2>/dev/null || true
echo
