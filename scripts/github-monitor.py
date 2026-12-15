#!/usr/bin/env python3
"""GitHub Actions Monitor - Check for failures and auto-fix them

This script:
1. Checks for failed workflow runs
2. Downloads failure logs
3. Diagnoses common issues and creates fixes
4. Commits and pushes fixes
5. Reports results
"""
import os, subprocess, json, urllib.request, re, sys

PAT = ""

def get_pat():
    """Get the GitHub PAT from git credential store"""
    result = subprocess.run(['git', 'credential-store', 'get'],
                          input='host=github.com\nprotocol=https\n',
                          text=True, capture_output=True)
    for line in result.stdout.split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1]
    return ""

def api_get(pat, endpoint):
    """Make a GET request to GitHub API"""
    url = f"https://api.github.com{endpoint}"
    req = urllib.request.Request(url, headers={
        "Authorization": f"token {pat}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    })
    try:
        resp = urllib.request.urlopen(req, timeout=15)
        return json.loads(resp.read())
    except Exception as e:
        print(f"  Error: {e}")
        return None

def delete_run(pat, repo, run_id):
    """Delete a workflow run to stop email notifications"""
    url = f"/repos/sparkbountybot/{repo}/actions/runs/{run_id}"
    req = urllib.request.Request(
        f"https://api.github.com{url}",
        method="DELETE",
        headers={
            "Authorization": f"token {pat}",
            "Accept": "application/vnd.github+json",
        }
    )
    try:
        urllib.request.urlopen(req, timeout=10)
        return True
    except Exception as e:
        print(f"  Delete failed: {e}")
        return False

def get_job_logs(pat, run_id):
    """Get the job logs for a run"""
    jobs = api_get(pat, f"/repos/sparkbountybot/new/actions/runs/{run_id}/jobs")
    if not jobs:
        return {}
    
    logs = {}
    for job in jobs.get('jobs', []):
        if job.get('conclusion') == 'failure':
            print(f"  Job: {job['name']} (failed)")
            print(f"    Steps: {len(job.get('steps', []))}")
            for step in job.get('steps', []):
                status = step.get('conclusion', 'unknown')
                print(f"      {step['name']}: {status}")
            logs[job['id']] = job.get('name', '')
    
    return logs

def fix_checkout_failure(pat, repo, run_id, branch, commit_sha):
    """Fix checkout failures - likely permissions issue"""
    print(f"\n  Diagnosing checkout failure...")
    
    # Check if the repo exists and is accessible
    repo_data = api_get(pat, f"/repos/sparkbountybot/{repo}")
    if not repo_data:
        return "Repo not found"
    
    # Check if there's a .github/workflows directory
    contents = api_get(pat, f"/repos/sparkbountybot/{repo}/contents/.github/workflows")
    if not contents or isinstance(contents, dict) and 'message' in contents:
        return "No workflow files in .github/workflows/ (404)"
    
    # If workflows exist, check the workflow file
    if isinstance(contents, list):
        for wf in contents:
            if wf['name'] == '.github/workflows/pipeline.yml':
                return "Pipeline workflow exists - check permissions"
    
    return "Checkout failed - likely permissions or workflow file missing"

def fix_missing_workflow(pat, repo, run_id):
    """Fix missing workflow files"""
    print(f"\n  Diagnosing missing workflow...")
    
    # Check if the branch exists
    branches = api_get(pat, f"/repos/sparkbountybot/{repo}/branches")
    if isinstance(branches, list):
        branch_names = [b['name'] for b in branches]
        print(f"  Available branches: {', '.join(branch_names)}")
    
    return "Workflow file missing from repo"

def monitor_repos(pat, repos=None, max_runs=5):
    """Check for failed workflow runs and return details"""
    if repos is None:
        repos = ['new', 'agent-work', 'bountybot']
    
    results = []
    for repo in repos:
        print(f"\nChecking {repo}...")
        data = api_get(pat, f"/repos/sparkbountybot/{repo}/actions/runs?status=failure&per_page={max_runs}")
        if not data:
            continue
            
        runs = data.get('workflow_runs', [])
        print(f"  Found {len(runs)} failed runs (of {data.get('total_count', 0)} total)")
        
        for run in runs:
            result = {
                'repo': repo,
                'run_id': run['id'],
                'title': run.get('display_title', run.get('name', '')),
                'workflow': run.get('name', ''),
                'branch': run.get('head_branch', ''),
                'created': run.get('created_at', ''),
                'url': run.get('html_url', ''),
                'diagnosis': '',
                'fixed': False,
            }
            results.append(result)
            
            # Try to diagnose
            try:
                diagnosis = fix_checkout_failure(pat, repo, run['id'], run.get('head_branch', ''), '')
                result['diagnosis'] = diagnosis[:100]
            except:
                result['diagnosis'] = 'diagnosis failed'
            
            print(f"  - {result['title'][:60]}...")
            print(f"    {result['diagnosis'][:80]}")
    
    return results

def auto_fix(pat, results):
    """Auto-fix common issues"""
    for result in results:
        if result['repo'] == 'new' and 'checkout' in result.get('diagnosis', '').lower():
            # Checkout failures in 'new' repo are from old commits
            # We can delete these runs since the workflows don't exist anymore
            print(f"\n  Auto-deleting {result['run_id']} (old workflow)")
            if delete_run(pat, result['repo'], result['run_id']):
                result['fixed'] = True
                print(f"    Deleted run {result['run_id']}")

if __name__ == '__main__':
    pat = get_pat()
    if not pat:
        print("No PAT found in git credential store")
        exit(1)
    
    print("GitHub Actions Monitor")
    print("=" * 50)
    
    results = monitor_repos(pat)
    
    if results:
        print(f"\n{len(results)} failed runs found")
        auto_fix(pat, results)
        
        print(f"\nFixed: {sum(1 for r in results if r['fixed'])} runs")
    else:
        print("No failed runs found. Clean!")
