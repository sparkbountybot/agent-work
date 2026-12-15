#!/usr/bin/env python3
"""Automated email sender via Gmail SMTP

Usage:
  python3 scripts/send_email.py --to "recipient@email.com" --subject "Subject" --html "<h1>Hello</h1>"
  python3 scripts/send_email_from_draft.py --draft /path/to/draft.md --to recipient@email.com
"""
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import argparse
import os
import json
import base64
import urllib.request
import sys


# Configuration
SMTP_HOST = 'smtp.gmail.com'
SMTP_PORT = 465
SMTP_USER = 'sparkbountybot@gmail.com'
APP_PASSWORD = 'yapsgquctthzrymv'  # From Google App Passwords


def send_email(to, subject, body_html=None, body_text=None):
    """Send email via Gmail SMTP with app password"""
    try:
        msg = MIMEMultipart('alternative')
        msg['From'] = SMTP_USER
        msg['To'] = to
        msg['Subject'] = subject

        if body_html:
            msg.attach(MIMEText(body_html, 'html'))
        if body_text:
            msg.attach(MIMEText(body_text, 'plain'))

        # Send via SMTP SSL
        context = ssl.create_default_context()
        server = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=context)
        server.login(SMTP_USER, APP_PASSWORD)
        server.sendmail(SMTP_USER, to, msg.as_string())
        server.quit()

        print(f"✅ Email sent to {to}")
        return True

    except Exception as e:
        print(f"❌ SMTP failed: {e}")
        # Try OAuth fallback
        return send_via_oauth(to, subject, body_html, body_text)


def send_via_oauth(to, subject, body_html=None, body_text=None):
    """Fallback: send via Gmail API with OAuth"""
    try:
        TOKEN_FILE = '/sandbox/.hermes/google_token.json'
        if not os.path.exists(TOKEN_FILE):
            print(f"⚠️  OAuth token not found: {TOKEN_FILE}")
            return False

        with open(TOKEN_FILE) as f:
            token_data = json.load(f)

        refresh_token = token_data.get('refresh_token')
        client_id = token_data.get('client_id')
        client_secret = token_data.get('client_secret')

        if not all([refresh_token, client_id, client_secret]):
            print("⚠️  Incomplete OAuth credentials")
            return False

        # Refresh token
        refresh_data = {
            'client_id': client_id,
            'client_secret': client_secret,
            'refresh_token': refresh_token,
            'grant_type': 'refresh_token'
        }

        req = urllib.request.Request(
            'https://oauth2.googleapis.com/token',
            data=json.dumps(refresh_data).encode(),
            headers={'Content-Type': 'application/x-www-form-urlencoded'}
        )

        resp = urllib.request.urlopen(req, timeout=15)
        token_result = json.loads(resp.read())
        access_token = token_result.get('access_token')

        if not access_token:
            print("⚠️  OAuth refresh failed - no access token")
            return False

        # Create message
        msg = MIMEMultipart('alternative')
        msg['From'] = SMTP_USER
        msg['To'] = to
        msg['Subject'] = subject

        if body_html:
            msg.attach(MIMEText(body_html, 'html'))
        if body_text:
            msg.attach(MIMEText(body_text, 'plain'))

        # Base64 encode for Gmail API
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()

        # Send via Gmail API
        payload = {'raw': raw}
        api_req = urllib.request.Request(
            'https://gmail.googleapis.com/gmail/v1/users/me/messages/send',
            data=json.dumps(payload).encode(),
            headers={
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            }
        )

        resp = urllib.request.urlopen(api_req, timeout=30)
        result = json.loads(resp.read())

        print(f"✅ OAuth email sent: {result.get('id', 'unknown')}")
        return True

    except Exception as e:
        print(f"❌ OAuth error: {e}")
        return False


def send_from_draft(draft_path, recipient):
    """Parse a markdown draft and send email"""
    if not os.path.exists(draft_path):
        print(f"❌ Draft file not found: {draft_path}")
        return False

    with open(draft_path) as f:
        draft = f.read()

    # Parse draft - extract subject and body
    lines = draft.split('\n')
    subject = "Partnership Inquiry"
    body_lines = []
    in_body = False

    for line in lines:
        if line.startswith('Subject:'):
            subject = line.replace('Subject:', '').strip()
            in_body = True
        elif in_body and not line.startswith('Subject:'):
            body_lines.append(line)

    body_text = '\n'.join(body_lines).strip()

    # Convert markdown to HTML (basic)
    body_html = f"""
    <!DOCTYPE html>
    <html>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto;">
    <h2 style="color: #2c3e50;">Hello 0day Rubbish team,</h2>
    {body_text.replace('\n\n', '<br><br>').replace('\n', '<br>')}
    <hr style="border: 1px solid #eee; margin: 20px 0;">
    <p style="color: #7f8c8d; font-size: 0.9em;">
    Andy Riedinger<br>
    Founder & Chief Dismantler, NexusShield<br>
    github: sparkbountybot
    </p>
    </body>
    </html>
    """

    print(f"From: {draft_path}")
    print(f"To: {recipient}")
    print(f"Subject: {subject}")
    print()

    return send_email(recipient, subject, body_html=body_html, body_text=body_text)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Send email via Gmail')
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--to', help='Recipient email')
    group.add_argument('--draft', help='Draft file to parse and send')
    parser.add_argument('--subject', help='Email subject')
    parser.add_argument('--html', help='HTML body content')
    parser.add_argument('--text', help='Plain text body content')

    args = parser.parse_args()

    if args.draft and args.to:
        send_from_draft(args.draft, args.to)
    elif args.to and (args.html or args.text):
        send_email(args.to, args.subject or 'No Subject', body_html=args.html, body_text=args.text)
    else:
        print("Usage:")
        print("  python3 send_email.py --to <email> --subject <subject> --text <body>")
        print("  python3 send_email.py --draft <draft.md> --to <email>")
        sys.exit(1)
