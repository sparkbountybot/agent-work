# How to Submit the Welford PR

## One-time setup (once per machine):

1. **Export your PAT**:
   ```powershell
   $env:TT_METAL_PAT = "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"
   ```

2. **Clone agent-work deliverables**:
   ```powershell
   git clone https://github.com/sparkbountybot/agent-work.git ~/agent-work
   ```

## Run the submission:

```powershell
cd ~/agent-work/scripts
bash submit-welford-pr.sh
```

This script will:
1. Clone your fork of tt-metal (if not present)
2. Create a branch with the parallel kernel files
3. Push to your fork
4. Create a PR to tenstorrent/tt-metal
5. Link to bounty issue #69121

## Verify:
- Check https://github.com/tenstorrent/tt-metal/pulls for your PR
- Check that it's linked to bounty issue #69121

## Troubleshooting:
- "Authentication failed" → Make sure TT_METAL_PAT is set
- "Branch already exists" → Delete the branch and try again
- "PR already exists" → Check if it was already submitted

