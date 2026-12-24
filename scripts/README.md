# Scripts Directory

## Organization

- `bounty/` - Bounty hunting scripts (scanner, hunter, monitor, executor, checklist)
- `coord/` - Coordination and task management (task_queue, task_runner, task_sync)
- `monitor/` - Monitoring scripts (github_monitor, dashboard)
- `utils/` - Utility scripts (feedback, options_executor)

## Quick Reference

### Bounty Scripts
- `auto_bounty_scanner.py` - Main scanner that finds new bounties
- `bounty_hunter.py` - Ranks programs by ROI/competition
- `bounty_monitor.py` - Tracks active programs & payouts
- `bounty_executor.py` - Runs vulnerability scans
- `bounty_checklist.py` - Validates reports before submission

### Coordination
- `task_queue.py` - Task state management and priorities
- `task_runner.sh` - Sequential task execution
- `task_sync.sh` - GitHub & local sync

### Monitoring
- `github-monitor.py` - GitHub issue/PR monitoring
- `dashboard.py` - Web dashboard (Planned)

### Utils
- `feedback.py` - Report quality feedback loop
- `options_executor.py` - Task-specific option handling

## Usage

```bash
# Scan for new bounties
python3 scripts/bounty/auto_bounty_scanner.py

# Check active tasks
python3 scripts/coord/task_queue.py list

# Execute next task
python3 scripts/coord/task_runner.sh
```
