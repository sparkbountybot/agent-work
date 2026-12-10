# Task: TT-003 — Job Discovery Bot

---
id: TT-003
type: coding
priority: high
assignee: andy-pc
created: 2026-12-09T22:00Z
status: open
---

# Automated Job/Opportunity Discovery

## Objective
Build a bot that monitors GitHub, HackerOne, Bugcrowd, and other platforms for cybersecurity/bounty opportunities that NexusShield can work on. This is critical — we need to catch opportunities early.

## Context
- We have a broken Gmail pipeline that was supposed to catch job/invoice alerts
- We have bounty scanner scripts in sandbox-savefile that need network access
- We've been missing opportunities because nothing automated was watching

## Deliverables
- [ ] Script that queries GitHub issues/PRs for security-related bounties
  - Search for issues with labels: `bounty`, `bug-hunt`, `governance-bounty`, `good-first-issue`
  - Filter by relevance: cybersecurity, pentesting, bug bounty, security audit
  - Check for dollar amounts in issue descriptions (some repos have bounties in issue bodies)
- [ ] Script that queries HackerOne/Bugcrowd API for open programs
  - Find programs that match our skill set (web security, API security, cloud)
  - Filter by bounty size
- [ ] Output a `state/discovered_opportunities.json` with:
  - URL, title, platform, bounty amount, deadline, status, relevance score
- [ ] Make it runnable via `python scripts/job_discovery.py`
- [ ] Add a GitHub Actions workflow to run it daily: `job-discovery.yml`

## Constraints
- Must not exceed API rate limits (use polling intervals)
- Must handle auth failures gracefully
- Output should be merge-safe JSON (append only, no overwrites)

## Resources
- GitHub API: `https://api.github.com/search/issues?q=label:bounty+is:open`
- GitHub API: `https://api.github.com/search/code?q=language:python+lang:python&per_page=5`
- Sandbox-savefile scripts: `bounty_scanner.py`, `bounty_hunter.py` (both reference `gh` CLI which needs fixing)
- Google Sheets API (optional — for the hybrid Sheets/CSV system we discussed)

## Notes
- Andy prefers mobile-first, simple output
- Output should be human-readable: print a table to stdout, save JSON to disk
- Relevance scoring: cybersecurity keyword matches, bounty size, recency
