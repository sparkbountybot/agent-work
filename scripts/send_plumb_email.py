#!/usr/bin/env python3
"""Send the Plumb partnership email via Gmail OAuth"""
import json, base64, urllib.request, sys

# Read the draft
with open('/sandbox/agent-work/deliverables/nexusshield_exploit_garbage_email.md', 'r') as f:
    draft_content = f.read()

# Parse the email from the draft
lines = draft_content.split('\n')
recipient = 'contact@0day-rubbish.com'
subject = 'NexusShield Partnership — Compute, Research Output, Training Data'
body = []
in_body = False
for line in lines:
    if line.startswith('Hello '):
        in_body = True
    if in_body:
        body.append(line)

body_text = '\n'.join(body)

# Convert to HTML
html_body = f"""
<!DOCTYPE html>
<html>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
{body_text.replace('\n\n', '<br><br>').replace('\n', '<br>')}
</body>
</html>
"""

# Create MIME message
message = f"""To: {recipient}
Subject: {subject}
MIME-Version: 1.0
Content-Type: text/html; charset=utf-8
Content-Transfer-Encoding: 7bit

{body_text}
"""

# Base64 encode
encoded_message = base64.urlsafe_b64encode(message.encode()).decode()

# Create payload
payload = {
    'raw': encoded_message
}

# Read OAuth token
with open('/sandbox/.hermes/google_token.json', 'r') as f:
    token_data = json.load(f)

refresh_token = token_data['refresh_token']
client_id = token_data['client_id']
client_secret = token_data['client_secret']

# Refresh token first
print("Refreshing OAuth token...")
refresh_data = {
    'client_id': client_id,
    'client_secret': client_secret,
    'refresh_token': refresh_token,
    'grant_type': 'refresh_token'
}

refresh_req = urllib.request.Request(
    'https://oauth2.googleapis.com/token',
    data=json.dumps(refresh_data).encode(),
    headers={'Content-Type': 'application/x-www-form-urlencoded'}
)

try:
    refresh_resp = urllib.request.urlopen(refresh_req, timeout=15)
    refresh_result = json.loads(refresh_resp.read())
    access_token = refresh_result['access_token']
    print(f"✅ Token refreshed successfully")
except Exception as e:
    print(f"❌ Token refresh failed: {e}")
    sys.exit(1)

# Send email
print("Sending email...")
send_data = json.dumps(payload).encode()
send_req = urllib.request.Request(
    'https://gmail.googleapis.com/gmail/v1/users/me/messages/send',
    data=send_data,
    headers={
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
)

try:
    send_resp = urllib.request.urlopen(send_req, timeout=30)
    send_result = json.loads(send_resp.read())
    print(f"✅ EMAIL SENT!")
    print(f"   Message ID: {send_result['id']}")
    print(f"   To: {recipient}")
    print(f"   Subject: {subject}")
except Exception as e:
    print(f"❌ Send failed: {e}")
    if hasattr(e, 'read'):
        print(f"   Response: {e.read().decode()}")
    sys.exit(1)
