#!/usr/bin/env python3
"""
Auto-Bounty-Scanner — Continuously finds and evaluates bounties
"""
import json
import os
import requests
from datetime import datetime, timezone
from pathlib import Path

# Configuration
BountyTypes = ["github", "hackerone", "bugcrowd", "custom"]
ValueThresholds = {
    "github": {"min": 100, "priority": "high"},
    "hackerone": {"min": 500, "priority": "critical"},
    "bugcrowd": {"min": 500, "priority": "critical"},
    "custom": {"min": 1000, "priority": "critical"}
}

class BountyScanner:
    def __init__(self):
        self.results = {"bounties": [], "scanned_at": datetime.now(timezone.utc).isoformat(), "sources": []}
        self.found_bounties = set()  # Track what we've already seen
    
    def scan_github(self, repos=None, labels=None):
        """Scan GitHub for bounty issues"""
        results = []
        
        # Default repos to scan if none specified
        if repos is None:
            repos = ["tenstorrent/tt-metal", "grafana/grafana", "openai/whisper", 
                     "pytorch/pytorch", "tensorflow/tensorflow"]
        
        # Default labels
        if labels is None:
            labels = ["bounty", "bug-hunt", "governance-bounty", "paid-contribution"]
        
        for repo in repos:
            for label in labels:
                try:
                    url = f"https://api.github.com/repos/{repo}/issues"
                    params = {
                        "labels": label,
                        "state": "open",
                        "per_page": 30,
                        "sort": "created",
                        "direction": "desc"
                    }
                    headers = {"Accept": "application/vnd.github.v3+json"}
                    
                    # Add PAT for authenticated requests
                    if "SCAN_PAT" in os.environ:
                        headers["Authorization"] = f"token {os.environ['SCAN_PAT']}"
                    
                    response = requests.get(url, params=params, headers=headers, timeout=30)
                    
                    if response.status_code == 200:
                        issues = response.json()
                        
                        for issue in issues:
                            # Extract bounty info from issue
                            bounty = self.extract_bounty_info(issue, repo, label)
                            if bounty:
                                results.append(bounty)
                                
                                # Track found bounties
                                bounty_id = f"{repo}/{issue['number']}"
                                if bounty_id not in self.found_bounties:
                                    self.found_bounties.add(bounty_id)
                        
                        self.results["sources"].append({"repo": repo, "label": label, "count": len(issues)})
                
                except Exception as e:
                    print(f"Error scanning {repo}/{label}: {str(e)}")
        
        return results
    
    def extract_bounty_info(self, issue, repo, label):
        """Extract bounty information from an issue"""
        # Check for dollar amounts in title and body
        title = issue.get('title', '')
        body = issue.get('body', '') or ''
        content = f"{title} {body}"
        
        # Look for bounty amounts
        bounty_amount = self.extract_dollar_amount(content)
        
        # Check if it's actually a bounty (has dollar amount or specific labels)
        is_bounty = (
            bounty_amount is not None or 
            "bounty" in label.lower() or 
            "paid" in label.lower() or
            "bounty" in title.lower() or
            "bug-hunt" in title.lower()
        )
        
        if not is_bounty:
            return None
        
        # Extract additional details
        return {
            "id": issue["number"],
            "repo": repo,
            "title": title,
            "url": issue["html_url"],
            "amount": bounty_amount,
            "priority": "high" if bounty_amount and bounty_amount > 1000 else "medium",
            "state": "open",
            "created": issue["created_at"],
            "updated": issue["updated_at"],
            "comments": issue["comments"],
            "labels": [l["name"] for l in issue.get("labels", [])],
            "type": "github",
            "description": body[:500] if body else "",
            "assignees": [a["login"] for a in issue.get("assignees", [])]
        }
    
    def extract_dollar_amount(self, text):
        """Extract dollar amount from text"""
        import re
        matches = re.findall(r'\$(\d[\d,]*\.?\d*)', text)
        amounts = []
        for m in matches:
            try:
                val = float(str(m).replace(',', ''))
                if val > 0:
                    # Check for multipliers
                    if 'm' in text.lower() or 'million' in text.lower():
                        val *= 1_000_000
                    elif 'k' in text.lower() or 'thousand' in text.lower():
                        val *= 1_000
                    amounts.append(val)
            except:
                pass
        return max(amounts) if amounts else None
    
    def scan_hackerone(self, program_ids=None):
        """Scan HackerOne for bounties"""
        results = []
        
        if program_ids is None:
            # Common programs known to have bounties
            program_ids = ["github", "mozilla", "cloudflare", "automattic"]
        
        for program_id in program_ids:
            try:
                url = f"https://hackerone.com/api/v2/{program_id}"
                headers = {"Accept": "application/json"}
                
                response = requests.get(url, headers=headers, timeout=30)
                
                if response.status_code == 200:
                    program = response.json()
                    
                    # Extract bounty information
                    bounty = {
                        "id": program_id,
                        "repo": f"hackerone/{program_id}",
                        "title": f"HackerOne Program: {program.get('name', program_id)}",
                        "url": f"https://hackerone.com/{program_id}",
                        "amount": program.get('max_bounty', 0),
                        "priority": "critical",
                        "state": "open",
                        "created": datetime.now(timezone.utc).isoformat(),
                        "updated": datetime.now(timezone.utc).isoformat(),
                        "comments": 0,
                        "labels": ["hackerone", "bug-bounty"],
                        "type": "hackerone",
                        "description": program.get('description', '')[:500] if program.get('description') else "",
                        "assignees": []
                    }
                    
                    results.append(bounty)
                    self.found_bounties.add(f"hackerone/{program_id}")
            
            except Exception as e:
                print(f"Error scanning HackerOne program {program_id}: {str(e)}")
        
        return results
    
    def scan_bugcrowd(self, program_ids=None):
        """Scan Bugcrowd for bounties"""
        results = []
        
        if program_ids is None:
            program_ids = ["shopify", "automattic", "mozilla"]
        
        for program_id in program_ids:
            try:
                url = f"https://bugcrowd.com/programs/{program_id}"
                headers = {"Accept": "application/json"}
                
                response = requests.get(url, headers=headers, timeout=30)
                
                if response.status_code == 200:
                    program = response.json()
                    
                    bounty = {
                        "id": program_id,
                        "repo": f"bugcrowd/{program_id}",
                        "title": f"Bugcrowd Program: {program.get('name', program_id)}",
                        "url": f"https://bugcrowd.com/{program_id}",
                        "amount": program.get('max_bounty', 0),
                        "priority": "critical",
                        "state": "open",
                        "created": datetime.now(timezone.utc).isoformat(),
                        "updated": datetime.now(timezone.utc).isoformat(),
                        "comments": 0,
                        "labels": ["bugcrowd", "bug-bounty"],
                        "type": "bugcrowd",
                        "description": program.get('description', '')[:500] if program.get('description') else "",
                        "assignees": []
                    }
                    
                    results.append(bounty)
                    self.found_bounties.add(f"bugcrowd/{program_id}")
            
            except Exception as e:
                print(f"Error scanning Bugcrowd program {program_id}: {str(e)}")
        
        return results
    
    def save_results(self):
        """Save scan results to file"""
        os.makedirs('/tmp', exist_ok=True)
        with open('/tmp/bounty_scan_result.json', 'w') as f:
            json.dump(self.results, f, indent=2)
        
        # Also create a simple text file with new bounties
        with open('/tmp/new_bounties.txt', 'w') as f:
            for bounty in self.results["bounties"]:
                f.write(f"{bounty['repo']}/{bounty['id']} - ${bounty['amount']}
")
    
    def run(self, bounty_type="all"):
        """Run the scanner for specified types"""
        print(f"Starting bounty scan for {bounty_type}...")
        
        if bounty_type == "all" or bounty_type == "github":
            results = self.scan_github()
            self.results["bounties"].extend(results)
        
        if bounty_type == "all" or bounty_type == "hackerone":
            results = self.scan_hackerone()
            self.results["bounties"].extend(results)
        
        if bounty_type == "all" or bounty_type == "bugcrowd":
            results = self.scan_bugcrowd()
            self.results["bounties"].extend(results)
        
        # Save results
        self.save_results()
        
        # Print summary
        print(f"Scan complete. Found {len(self.results['bounties'])} bounties.")
        for bounty in self.results["bounties"][:5]:  # Print first 5
            print(f"  {bounty['repo']}/{bounty['id']} - ${bounty['amount']}")

if __name__ == "__main__":
    scanner = BountyScanner()
    scanner.run()
