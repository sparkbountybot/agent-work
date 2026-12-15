# OpenClaw Task: Send NexusShield Partnership Email to 0day-rubbish.com

## Priority: HIGH
This is the partnership email to contact@0day-rubbish.com about Plumb pipeline.

## Script Location
`/sandbox/agent-work/scripts/send_email.py`

## Draft Location
`/sandbox/agent-work/deliverables/nexusshield_exploit_garbage_email.md`

## Execution Command
```bash
cd /sandbox/agent-work && python3 scripts/send_email.py \
  --draft /sandbox/agent-work/deliverables/nexusshield_exploit_garbage_email.md \
  --to contact@0day-rubbish.com
```

## What This Does
1. Reads the partnership email draft
2. Converts it from markdown to HTML
3. Sends via Gmail SMTP (smtp.gmail.com:465)
4. Uses OAuth fallback if SMTP fails

## Expected Output
```
From: /sandbox/agent-work/deliverables/nexusshield_exploit_garbage_email.md
To: contact@0day-rubbish.com
Subject: NexusShield Partnership — Compute, Research Output, Training Data

✅ Email sent to contact@0day-rubbish.com
```

## Error Handling
- If SMTP fails: automatically tries OAuth fallback
- If both fail: prints error and exits with code 1
- Check inbox spam folder for delivered email

## Prerequisites
- GMAIL_APP_PASSWORD set in environment (app password: yapsgquctthzrymv)
- Network access to smtp.gmail.com:465 or gmail.googleapis.com
- Python 3 with smtplib, ssl, email modules (all standard library)

## Verification
After sending, check that:
1. No errors printed
2. "✅ Email sent" message appears
3. Email appears in sent items of sparkbountybot@gmail.com
4. No bounce/rejection emails

## Notes
- The email is already drafted and ready - just execute
- This is the NexusShield/Plumb partnership outreach
- Contact: Andy Riedinger, Founder & Chief Dismantler
- GitHub: sparkbountybot
