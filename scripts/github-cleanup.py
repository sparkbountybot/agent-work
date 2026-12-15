#!/usr/bin/env python3
"""Clean up old GitHub Actions runs to stop email notifications"""
import os, subprocess, json, urllib.request, time

PAT = ""

def get_pat():
    result = subprocess.run(['git', 'credential-store', 'get'],
                          input='host=github.com\nprotocol=https\n',
                          text=True, capture_output=True)
    for line in result.stdout.split('\n'):
        if line.startswith('password='):
            return line.split('=', 1)[1]
    return ""

def delete_runs(pat, repo, per_page=100):
    """Delete all failed runs for a repo"""
    headers = {
        "Authorization": f"token {pat}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    
    deleted = 0
    url = f"https://api.github.com/repos/sparkbountybot/{repo}/actions/runs?status=failure&per_page={per_page}"
    
    while url:
        req = urllib.request.Request(url, headers=headers)
        try:
            resp = urllib.request.urlopen(req, timeout=15)
            data = json.loads(resp.read())
            runs = data.get('workflow_runs', [])
            
            if not runs:
                break
                
            print(f"  Deleting {len(runs)} runs from {repo}...")
            for run in runs:
                run_url = f"/repos/sparkbountybot/{repo}/actions/runs/{run['id']}"
                delete_req = urllib.request.Request(
                    f"https://api.github.com{run_url}",
                    method="DELETE",
                    headers=headers
                )
                try:
                    urllib.request.urlopen(delete_req, timeout=10)
                    deleted += 1
                    print(f"    Deleted run {run['id']}")
                except Exception as e:
                    print(f"    Failed: {e}")
                
                # Rate limit: 50 requests per minute
                time.sleep(1.2)
            
            # Check for next page
            url = None
            if len(runs) == per_page:
                url = f"https://api.github.com/repos/sparkbountybot/{repo}/actions/runs?status=failure&per_page={per_page}&page="
                print(f"  More pages to process...")
            else:
                break
        except Exception as e:
            print(f"  Error fetching: {e}")
            break
    
    print(f"  Total deleted: {deleted}")
    return deleted

if __name__ == '__main__':
    pat = get_pat()
    if not pat:
        print("No PAT found")
        exit(1)
    
    print("GitHub Actions Cleanup")
    print("=" * 50)
    
    repos = ['new', 'agent-work', 'bountybot']
    for repo in repos:
        print(f"\n=== {repo} ===")
        delete_runs(pat, repo)
    
    print("\nDone! Check your inbox.")
