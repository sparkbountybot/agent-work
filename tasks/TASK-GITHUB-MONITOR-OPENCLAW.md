# GitHub Actions Monitor - OpenClaw Task

## Purpose
Automated monitoring and fixing of GitHub Actions failures across sparkbountybot repos

## Schedule
Run every 5 minutes via OpenClaw

## Instructions for OpenClaw

1. **Run the monitor**:
   ```bash
   cd /sandbox/agent-work
   python3 scripts/github-monitor.py
   ```

2. **If failures detected**:
   - Save results to `agent-work/results/github-monitor/run-{timestamp}.json`
   - Try to auto-fix common issues
   - For unknown issues: create a task in `agent-work/tasks/`

3. **If cleanup needed**:
   - Run: `python3 scripts/github-cleanup.py`
   - Log results in `agent-work/logs/monitor-log.md`

4. **Report**:
   - Summarize any failures found
   - Note what was fixed
   - Flag any issues that need human review

## Output Format
```
GitHub Actions Monitor - {timestamp}
====================================
Repos checked: new, agent-work, bountybot
Total failed runs: X (Y auto-fixed)
Issues requiring attention: Z
```

## Notes
- Check all repos in sparkbountybot org
- Auto-fix: permissions issues, missing files, syntax errors
- Log: anything unusual or complex
- Don't interrupt user's workflow
