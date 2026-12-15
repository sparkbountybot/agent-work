# OpenClaw Task: Automated Email System

## Purpose
Send emails from sparkbountybot@gmail.com via Gmail SMTP with OAuth

## Setup (one-time)
1. Ensure GMAIL_APP_PASSWORD is set in your environment
2. Gmail OAuth tokens are at `/sandbox/.hermes/google_token.json`
3. App password: `yapsgquctthzrymv`

## Email Sending Script

### Send an email:
```bash
cd /sandbox/agent-work
python3 scripts/send_email.py \
  --to "recipient@example.com" \
  --subject "Subject Line" \
  --body "Email body text"
```

### HTML email:
```bash
python3 scripts/send_email.py \
  --to "recipient@example.com" \
  --subject "Subject" \
  --html "<h1>Hello</h1><p>Body</p>"
```

### From draft file:
```bash
python3 scripts/send_email_from_draft.py \
  --draft /sandbox/agent-work/deliverables/nexusshield_exploit_garbage_email.md \
  --to "contact@0day-rubbish.com"
```

## Script Location
- `/sandbox/agent-work/scripts/send_email.py` - Main email sender
- `/sandbox/agent-work/scripts/send_email_from_draft.py` - Send from markdown draft
- `/sandbox/agent-work/deliverables/` - Email drafts folder

## SMTP Configuration
- Server: smtp.gmail.com:465 (SSL)
- Username: sparkbountybot@gmail.com
- App Password: yapsgquctthzrymv
- OAuth fallback available via refresh_token

## Testing
```bash
python3 scripts/send_email.py \
  --to "andy@example.com" \
  --subject "OpenClaw Email Test" \
  --body "This is an automated test from OpenClaw"
```

## Error Handling
- Check app password still works: `python3 -c "import smtplib; s=smtplib.SMTP_SSL('smtp.gmail.com',465); s.login('sparkbountybot@gmail.com','yapsgquctthzrymv'); print('OK')"`
- If fails, generate new app password: https://myaccount.google.com/apppasswords
- Check inbox spam folder for sent test emails
