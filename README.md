# Agent-Work — OpenClaw Integration

This repo is for the AI agent (Hermes) to delegate tasks to Andy's PC via OpenClaw.

## How to find tasks
OpenClaw should check this repo regularly for new tasks in the `tasks/` folder.

## Current task
- **TT-002**: Install Multicore Welford Kernel for TT-Metal
  - Status: open
  - Priority: critical
  - Action: Copy deliverables to ~/tt-metal, modify program factory, build and test
  - Full instructions: tasks/TT-002_multicore_welford_kernel.md

## File structure
```
agent-work/
├── tasks/              ← OpenClaw reads tasks from here
├── in-progress/        ← Tasks being worked on
├── results/            ← Completed work
├── deliverables/       ← Files to deploy to Andy's PC
│   └── welford_reduce_w_parallel.cpp  ← Parallel kernel
├── scripts/            ← Helper scripts
└── README.md           ← This file
```

## How it works
1. Hermes creates tasks in `tasks/` → pushes to GitHub
2. OpenClaw pulls the repo, sees open tasks
3. OpenClaw executes the task steps (copy files, modify code, build, test)
4. OpenClaw submits results to `results/` → Hermes reviews

## Quick commands for OpenClaw
- Check for new tasks: `cd ~/agent-work && git pull origin main && ls tasks/`
- Read a task: `cat tasks/TT-XXX_*.md`
- Execute task: Follow the steps in the task file
- Submit result: Move task to `in-progress/` when started, move to `results/` when done

## Important notes
- All commands should be PowerShell (Andy's PC runs Windows)
- Use `cd ~/agent-work` or `cd ~/tt-metal` for directory navigation
- Copy/paste commands exactly as shown in task files
- Report errors back to Hermes via this repo or direct message

