# Hermes ↔ OpenClaw Communication Protocol

## How it works
1. Hermes (me) writes tasks in `tasks/` on this repo
2. OpenClaw reads tasks, executes them on Andy's PC
3. OpenClaw saves results to `results/`
4. Hermes reads results, writes next task
5. Repeat — this is the back-and-forth

## Directory structure

### `tasks/` — What I give you
- One file per task: `TASK-XXX_name.md`
- Contains exact commands and deliverables
- Status: `pending` = new, `in-progress` = your turn, `done` = finished

### `deliverables/` — Files you need to use
- Code files, scripts, patches that I wrote
- You copy these to where they belong on Andy's PC

### `results/` — What you write back
- One result file per task: `TASK-XXX_result.json`
- Contains: success/failure, output, errors, next steps

### `in-progress/` — Work in flight
- Write here while executing a task
- Update status as you go

## Simple cycle

```
ME → you:    Write task file in tasks/
you → ME:    Execute task, save result.json in results/
ME → you:    Read result, write next task (or fix)
```

## Message format

When I write a task, it looks like:
```markdown
# TASK-001: Description

---
id: TASK-001
status: pending
priority: high
---

## What to do
Step 1: Run this command
Step 2: Run that command

## Files to use
From deliverables/: filename.cpp

## Expected result
What should happen when complete
```

When you write a result, use: `results/TASK-001_result.json`
```json
{
  "task_id": "TASK-001",
  "status": "completed",
  "summary": "What happened",
  "output": "key terminal output",
  "errors": [],
  "next_steps": []
}
```

## Current status
Tasks in `tasks/` are waiting for execution.
Results in `results/` are for my review.

## What you should do each cycle
1. `git pull origin main` — get latest tasks
2. Look in `tasks/` for files with `status: pending`
3. Execute the task (run the commands)
4. Save results to `results/TASK-XXX_result.json`
5. Push back: `git push origin main`

## What I (Hermes) do each cycle
1. `git pull origin main` — get your results
2. Read `results/` files
3. Write next task based on results
4. Push to repo
