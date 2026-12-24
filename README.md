# Agent-Work — OpenClaw Integration

This repo is for the AI agent (Hermes) to delegate tasks to Andy's PC via OpenClaw.

## How to find tasks
OpenClaw should check this repo regularly for new tasks in the `tasks/` folder.

## Current tasks

### CRITICAL
- **bounty-001-cisa**: CISA Known Exploited Vulnerabilities Scan

### HIGH
- **bounty-002-sparkbountybot**: SparkBountyBot Repo Security Audit
- **bounty-003-nexuswebsite**: NexusShield Website Pentest
- **bounty-008-ai-llm**: AI Model Provider — LLM/API Security Audit
- **bounty-010-saas**: Popular SaaS — API & Auth Vulnerability Hunt
- **bounty-f29e72b026**: Bounty: Immunefi: Before launch Web3 Bounty
- **bounty-22f04578bf**: Bounty: Immunefi: Bug Bounty Programs Web3 Bounty

### MEDIUM
- **bounty-004-huntr**: Huntr Platform — New Bug Bounty Programs
- **bounty-005-hackerone**: HackerOne — New & Active Programs
- **bounty-006-github-advisory**: GitHub Advisory Database — Exploitability Check
- **bounty-007-cloudscan**: Cloud Provider Security — Public Misconfiguration Scanner
- **bounty-009-defi**: DeFi Protocol — Smart Contract & API Bounty Programs

### LOW
- **fin-005-ui-proxy**: UI (Ubiquiti) Sector Proxy Scan

## File structure
```
agent-work/
├── tasks/              ← OpenClaw reads tasks from here
├── in-progress/        ← Tasks being worked on
├── results/            ← Completed work
├── deliverables/       ← Files to deploy to Andy's PC
├── scripts/            ← Helper scripts
├── gsuite_tracker/     ← Google Sheets sync
└── README.md           ← This file
```

## How it works
1. Hermes creates tasks in `tasks/` → pushes to GitHub
2. OpenClaw pulls the repo, sees available tasks
3. OpenClaw executes the task steps (copy files, modify code, build, test)
4. OpenClaw submits results to `results/` → Hermes reviews

## Quick commands for OpenClaw
- Check for new tasks: `cd ~/agent-work && git pull origin main && ls tasks/`
- Read a task: `cat tasks/<task_id>.md`
- Execute task: Follow the steps in the task file
- Submit result: Move task to `in-progress/` when started, move to `results/` when done

## Important notes
- All commands should be PowerShell (Andy's PC runs Windows)
- Use `cd ~/agent-work` or `cd ~/tt-metal` for directory navigation
- Copy/paste commands exactly as shown in task files
- Report errors back to Hermes via this repo or direct message
