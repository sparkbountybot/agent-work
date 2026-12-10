# GitHub Actions — Submit PR Workflow

This workflow automates creating a Pull Request to tenstorrent/tt-metal for the Welford Multicore Optimization bounty.

## Setup (one-time)

### 1. Create a GitHub Personal Access Token (PAT)
1. Go to https://github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Give it a name like "tt-metal-submit"
4. **Scopes needed:**
   - `repo` (full control of private repositories)
   - `public_repo` (public repositories)
   - `write:packages` (optional, for package access)
5. Click "Generate token"
6. **Copy the token** — you'll only see it once

### 2. Store the PAT in GitHub Secrets
1. Go to your fork: https://github.com/YOUR_USERNAME/tt-metal/settings/secrets/actions
2. Click "New repository secret"
3. Name: `TT_METAL_PAT`
4. Value: [paste your PAT here]
5. Click "Add secret"

### 3. Trigger the Workflow
1. Go to your fork: https://github.com/YOUR_USERNAME/tt-metal/actions/workflows/submit-welford-pr.yml
2. Click "Run workflow" button
3. Fill in:
   - **Fork username**: Your GitHub username (e.g., sparkbountybot)
   - **Base branch**: main (default)
   - **PR title**: Multicore Welford reduce for W dimension (parallel implementation)
   - **PR body**: (leave blank, will use default)
4. Click "Run workflow"

### 4. Verify
- The workflow will:
  1. Checkout tenstorrent/tt-metal
  2. Create a branch in your fork
  3. Push the changes
  4. Create a PR to tenstorrent/tt-metal:main
  5. Link the PR to bounty issue #69121
- You'll see the PR at: https://github.com/tenstorrent/tt-metal/pulls

## Troubleshooting

### "Authentication failed" error
- Make sure the PAT has `repo` scope
- Make sure the PAT is not expired
- Check that the secret name is exactly `TT_METAL_PAT` (case-sensitive)

### "No changes to commit" error
- Make sure you've copied the parallel kernel files to your local tt-metal clone
- Run `git status` to verify files are tracked

### PR not showing up
- Check the Actions tab for workflow logs
- Look for errors in the "Create Pull Request" step

## Security Notes

- The PAT is stored encrypted in GitHub Secrets
- It's only used for this specific workflow
- You can revoke the PAT anytime from https://github.com/settings/tokens
- Best practice: create a new PAT for each project (rotate every 6-12 months)

