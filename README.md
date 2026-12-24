# Sentry Forge

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](https://github.com/sparkbountybot/sentry-forge/blob/main/LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Workflow Status](https://github.com/sparkbountybot/sentry-forge/actions/workflows/auto-bounty-scan.yml/badge.svg)](https://github.com/sparkbountybot/sentry-forge/actions)

## Automated security research, bounty hunting, and agent coordination platform

Sentry Forge automates the entire security bounty lifecycle: **discovery → triage → investigation → report submission → follow-up tracking**. It's designed for researchers who want consistent, trackable bounty hunting without losing momentum between sessions.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    SENTRY FORGE PLATFORM                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Discovery Engine                                               │
│  ├── bounty_scanner.py         Scan HackerOne/Bugcrowd/          │
│  │                             Immunefi for new bounties         │
│  ├── bounty_monitor.py       Track active programs & payouts     │
│  └── bounty_hunter.py       Rank programs by ROI/competition     │
│                                                                 │
│  Investigation Engine                                           │
│  ├── bounty_executor.py      Automated vulnerability scanning    │
│  ├── bounty_tracker.csv    Track findings & bounty status        │
│  ├── feedback.py             Report quality feedback loop        │
│  └── bounty_checklist.py   Pre-submission validation           │
│                                                                 │
│  Coordination Layer                                             │
│  ├── task_queue.py           Manage task state & priorities      │
│  ├── task_runner.sh          Execute tasks sequentially          │
│  ├── task_sync.sh            Sync local ↔ GitHub state           │
│  └── options_executor.py     Handle task-specific options        │
│                                                                 │
│  Monitoring & Reporting                                         │
│  ├── dashboard.py            Web dashboard (Planned v2)          │
│  ├── github_monitor.py     Monitor GitHub issues/PRs           │
│  └── google_tracker.py     Sync to Google Sheets               │
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│  GitHub Actions                                                 │
│  ├── auto-bounty-scan.yml      Scheduled bounty scanning         │
│  └── auto-bounty.yml           Auto-submission workflow         │
└─────────────────────────────────────────────────────────────────┘
```

## Project Structure

```
agent-work/
├── scripts/                    Core automation scripts
│   ├── auto_bounty_scanner.py  Scans for new bounty opportunities
│   ├── bounty_executor.py      Runs vulnerability scans
│   ├── bounty_hunter.py        Ranks programs by ROI metrics
│   ├── bounty_monitor.py       Tracks active programs & payouts
│   ├── bounty_tracker.csv      CSV tracker for findings
│   ├── bounty_checklist.py     Pre-submission validation
│   ├── feedback.py             Quality feedback loop
│   ├── task_queue.py           Task state management
│   ├── task_runner.sh          Sequential task execution
│   ├── task_sync.sh            GitHub ↔ local sync
│   ├── options_executor.py     Task-specific option handling
│   ├── github-monitor.py       GitHub issue/PR monitoring
│   └── dashboard.py            (Planned web dashboard)
├── tasks/                      Active task files
│   └── bounty-001-cisa.md      CISA KEV scan task
├── queue/                      Task queue index
│   └── index.json              JSON index of all tasks
├── deliverables/               Completed deliverables
├── results/                    Scan outputs & evidence
└── .github/workflows/          GitHub Actions CI
    ├── auto-bounty-scan.yml    Bounty scanning schedule
    └── auto-bounty.yml         Auto-submission workflow
```

## Getting Started

### Prerequisites

- Python 3.10+
- GitHub token with `repo` and `workflow` scopes
- Google OAuth credentials (for Sheet sync)

### Installation

```bash
cd scripts/
pip install requests pandas  # Core dependencies
```

### Quick Start

1. **Configure credentials**: Add your GitHub token to `.github/workflows/` secrets or environment
2. **Run scans**: `python scripts/auto_bounty_scanner.py`
3. **Review tasks**: Check `tasks/` directory for active bounty investigations
4. **Check workflows**: GitHub Actions run automatically on schedule (every 6 hours)

### Workflow Status

- ✅ `auto-bounty-scan.yml` — Scans for new bounties every 6 hours
- ✅ `auto-bounty.yml` — Processes discovered bounties and tracks submissions
- Both workflows use `GITHUB_TOKEN` and should pass successfully

## Core Scripts

| Script | Purpose |
|--------|---------|
| `auto_bounty_scanner.py` | Scans HackerOne, Bugcrowd, and other platforms for new bounties |
| `bounty_hunter.py` | Ranks bounty programs by expected return on investment |
| `bounty_monitor.py` | Tracks active programs, payout history, and competition |
| `bounty_executor.py` | Executes vulnerability scans against discovered targets |
| `bounty_checklist.py` | Validates reports before submission |
| `task_queue.py` | Manages task priorities and state transitions |
| `task_runner.sh` | Executes tasks in priority order |
| `task_sync.sh` | Synchronizes local state with GitHub |

## Monitoring

- **GitHub Issues**: Monitored via `github-monitor.py` and GitHub Actions
- **Google Sheets**: Project Tracker synced via Google Sheets API
- **Email**: Gmail monitoring via Google API (sparkbountybot@gmail.com)

## License

Apache-2.0 — See [LICENSE](LICENSE) for details.

## Contributing

Contributions welcome. Please follow these guidelines:

1. Keep scripts modular and well-documented
2. Add tests for new functionality
3. Update documentation when adding features
4. Use clear commit messages

## Contact

- **GitHub**: [sparkbountybot](https://github.com/sparkbountybot)
- **Email**: spark@sparkbountybot.com

---

*Sentry Forge — Automate. Investigate. Submit. Track.*
