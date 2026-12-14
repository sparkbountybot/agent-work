# TASK-099: System Diagnostic — Verify OpenClaw Execution

---
id: TASK-099
status: pending
priority: critical
---

## What to do

This is a diagnostic task to verify OpenClaw is properly reading and executing tasks.

1. Check if the agent can execute PowerShell scripts
2. Try running: `echo "OpenClaw is running" > /sandbox/agent-work/results/TASK-099_result.json`
3. Save the output to: `results/TASK-099_result.json`

## Expected result

If OpenClaw is working, it should create a file at:
`sandbox/agent-work/results/TASK-099_result.json`

with content indicating OpenClaw is operational.

## If this task executes successfully

It means the pipeline is working. Tasks from `tasks/` folder ARE being read and executed.

## If this task does NOT execute

Check:
- Is OpenClaw reading from the correct repo URL?
- Is it looking at the `tasks/` folder?
- Does it see files with `status: pending`?
