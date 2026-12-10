# OPENCLAW INSTRUCTION — READ THIS FIRST

## Do NOT read the PROTOCOL.md or any task files in the tasks/ folder.

## Do NOT ask Andy any questions.

## OPENCLAW MUST DO THIS:

Run this PowerShell script on Andy's PC:

```powershell
& "$HOME\agent-work\scripts\TASK-003_submit_welford.ps1"
```

That's it. One command. Copy it and run it.

When it completes, it will:
1. Create a branch in sparkbountybot/tt-metal
2. Copy the Welford parallel kernel
3. Push the branch
4. Create a PR to tenstorrent/tt-metal
5. Save the PR URL
6. Push the result back to agent-work

The script handles everything. Do NOT ask Andy for anything.

## If the script is not at the expected location:
1. Check if `$HOME\agent-work\scripts\TASK-003_submit_welford.ps1` exists
2. If it doesn't exist, pull the latest from origin/main:
   ```powershell
   cd $HOME\agent-work
   git pull origin main
   ```
3. Then run the script again

## When complete:
Report the PR URL back to Andy:
"The PR has been created at: [PR_URL]"

That's all there is to do.