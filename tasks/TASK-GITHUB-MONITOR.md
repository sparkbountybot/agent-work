# GitHub Actions Monitor

## Purpose
Monitor GitHub Actions runs for failures across all repos. Check every 5 minutes.

## Repos to Monitor
- sparkbountybot/new (website)
- sparkbountybot/agent-work (task coordination)
- sparkbountybot/bountybot (bounty hunting)
- Any other sparkbountybot repos that have workflows

## How to Run

### Manual Check
```bash
cd /sandbox/agent-work
python3 scripts/github-monitor.py
```

### Automated (via OpenClaw)
1. OpenClaw picks up this task every 5 minutes
2. Runs the monitor script
3. Saves results to `results/github-monitor/`
4. Reports failures

## Fixing Failures

When a failure is detected:

1. **Check the log file** - `results/github-monitor/run-{ID}.log`
2. **Identify the error type**:
   - Missing file → create placeholder or check gitignore
   - Missing dependency → add to requirements/setup
   - Syntax error → fix the code
   - Config error → fix the config
   - Test failure → investigate and fix

3. **Create a fix**:
   - Create a branch: `git checkout -b fix/{error-type}-{run-id}`
   - Make the fix
   - Commit and push
   - Create a PR

4. **Verify**:
   - Check if the workflow passes
   - Delete the old run to stop notifications

5. **Notify**: Send a message to the user with the fix summary

## Common Fixes

### Missing File/Directory
```bash
# Check if the file is in gitignore
cat .gitignore | grep -i "filename"
# If it's accidentally ignored, add it back
git add filename
git commit -m "fix: restore missing file"
```

### Missing Dependency
```bash
# Check requirements.txt or setup.py
# Add the missing package
pip install missing-package
# Update requirements.txt
```

### Syntax Error
```bash
# Check the error message for file:line
# Fix the syntax
git commit -m "fix: correct syntax error"
```

### Config Error
```bash
# Check the error message for the config
# Create or fix the config file
git commit -m "fix: correct config"
```

## Notes
- Runs are deleted after fixing (stops email notifications)
- Check all repos, not just new and agent-work
- If unsure about a fix, create a question task instead of auto-fixing
- Log results in `agent-work/logs/monitor-log.md`
