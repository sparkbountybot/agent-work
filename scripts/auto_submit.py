#!/usr/bin/env python3
"""
Auto-Submitter — Automatically creates PRs for found bounties
"""
import json
import os
import requests
from datetime import datetime, timezone

class AutoSubmitter:
    def __init__(self):
        self.pats = {
            "scan": os.environ.get("SCAN_PAT", ""),
            "fork": os.environ.get("FORK_PAT", ""),
            "tenstorrent": os.environ.get("TENSTORRENT_PAT", "")
        }
        self.fork_username = os.environ.get("FORK_USERNAME", "sparkbountybot")
        self.target_repos = os.environ.get("TARGET_REPOS", "tenstorrent/tt-metal,grafana/grafana,openai/whisper").split(",")
    
    def submit_to_repo(self, bounty, repo_name):
        """Submit a bounty to a specific repo"""
        try:
            # Check if repo is in our target list
            if repo_name not in self.target_repos:
                print(f"Skipping {repo_name} - not in target repos")
                return False
            
            # Create branch in fork
            branch_name = f"bounty-{bounty['id']}-{datetime.now(timezone.utc).strftime('%Y%m%d')}"
            
            # Create PR via GitHub API
            pr_data = {
                "title": f"Fix: {bounty['title'][:80]}...",
                "head": f"{self.fork_username}:{branch_name}",
                "base": "main",
                "body": f"# Bounty: {bounty['title']}

"
                        f"## Summary
Implement fix for {bounty['repo']}/#{bounty['id']}

"
                        f"## Details
- Bounty amount: ${bounty['amount']}
"
                        f"- Repository: {bounty['repo']}
"
                        f"- URL: {bounty['url']}

"
                        f"---
*Auto-submitted by NexusShield Bot*"
            }
            
            headers = {
                "Authorization": f"token {self.pats['fork']}",
                "Accept": "application/vnd.github.v3+json"
            }
            
            response = requests.post(
                f"https://api.github.com/repos/tenstorrent/tt-metal/pulls",
                headers=headers,
                json=pr_data,
                timeout=30
            )
            
            if response.status_code == 201:
                print(f"✅ PR created for {bounty['repo']}/{bounty['id']}")
                return True
            else:
                print(f"❌ Failed to create PR: {response.status_code}")
                print(response.json())
                return False
        
        except Exception as e:
            print(f"Error submitting {bounty['repo']}/{bounty['id']}: {str(e)}")
            return False
    
    def run(self):
        """Run the auto-submitter"""
        # Load scanned bounties
        try:
            with open('/tmp/bounty_scan_result.json', 'r') as f:
                bounties = json.load(f)['bounties']
        except:
            print("No scanned bounties found")
            return
        
        print(f"Submitting {len(bounties)} bounties...")
        
        for bounty in bounties:
            if self.submit_to_repo(bounty, bounty['repo']):
                print(f"✅ {bounty['repo']}/{bounty['id']} submitted")
            else:
                print(f"❌ {bounty['repo']}/{bounty['id']} failed")

if __name__ == "__main__":
    AutoSubmitter().run()
