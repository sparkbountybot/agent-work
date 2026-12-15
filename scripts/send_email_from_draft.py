#!/usr/bin/env python3
"""Send email from a markdown draft file

Usage:
  python3 send_email_from_draft.py --draft /path/to/draft.md --to recipient@email.com
"""
import sys
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import argparse

SMTP_HOST = 'smtp.gmail.com'
SMTP_PORT = 465
SMTP_USER = 'sparkbountybot@gmail.com'
APP_PASSWORD = 'yapsgquctthzrymv'


def send_email(to, subject, body):
    """Send email via Gmail SMTP"""
    try:
        msg = MIMEMultipart('alternative')
        msg['From'] = SMTP_USER
        msg['To'] = to
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        context = ssl.create_default_context()
        server = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=context)
        server.login(SMTP_USER, APP_PASSWORD)
        server.sendmail(SMTP_USER, to, msg.as_string())
        server.quit()

        return True, "Email sent successfully"
    except Exception as e:
        return False, str(e)


def parse_draft(draft_text, to):
    """Parse a markdown draft into email fields"""
    # Find subject line
    subject = "Partnership Inquiry"
    body_lines = []
    in_body = False

    for line in draft_text.split('\n'):
        if line.startswith('Subject:'):
            subject = line.replace('Subject:', '').strip()
            in_body = True
        elif in_body and not line.startswith('Subject:'):
            body_lines.append(line)

    body = '\n'.join(body_lines).strip()

    if not body:
        body = draft_text.split('\n\n', 1)[-1] if '\n\n' in draft_text else draft_text

    return subject, body


def main():
    parser = argparse.ArgumentParser(description='Send email from draft')
    parser.add_argument('--draft', required=True, help='Path to draft file')
    parser.add_argument('--to', required=True, help='Recipient email')
    args = parser.parse_args()

    if not os.path.exists(args.draft):
        print(f"Error: Draft file not found: {args.draft}")
        sys.exit(1)

    with open(args.draft) as f:
        draft_text = f.read()

    subject, body = parse_draft(draft_text, args.to)

    print(f"To: {args.to}")
    print(f"Subject: {subject}")
    print(f"Body preview: {body[:100]}...")

    success, message = send_email(args.to, subject, body)

    if success:
        print(f"✅ {message}")
        sys.exit(0)
    else:
        print(f"❌ Failed: {message}")
        sys.exit(1)


if __name__ == '__main__':
    main()
