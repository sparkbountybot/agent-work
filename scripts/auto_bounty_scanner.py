#!/usr/bin/env python3
"""Auto-Bounty-Scanner - Finds new bounties from multiple sources"""
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import requests


class BountyScanner:
    def __init__(self):
        self.bounties = []
        self.seen_issues = set()
        
        # Load existing bounties to avoid duplicates
        results_path = Path("/tmp/bounty_scan_results.json")
        if results_path.exists():
            try:
                with open(results_path, 'r') as f:
                    old_bounties = json.load(f)
                    for b in old_bounties.get('bounties', []):
                        self.seen_issues.add(b.get('url', b.get('id', '')))
            except Exception:
                pass

    def _extract_bounty_amount(self, title, body=""):
        """Extract dollar amount from title and body."""
        patterns = [
            r'\$([\d,]+\.?\d*)',
            r'\$[\s,]*(\d[\d,]*)',
            r'([\d,]+\.?\d*)\s*(USD|BND|BNT|tokens|XTM|usd)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, title + ' ' + body)
            if match:
                try:
                    amount = float(match.group(1).replace(',', ''))
                    if 'm' in title.lower() or 'million' in title.lower():
                        amount *= 1_000_000
                    elif 'k' in title.lower() or 'thousand' in title.lower():
                        amount *= 1_000
                    return int(amount)
                except Exception:
                    pass
        return 0

    def scan_tenstorrent(self):
        """Scan Tenstorrent tt-metal for bounty issues."""
        print("Scanning Tenstorrent tt-metal bounties...")
        
        repos = ['tenstorrent/tt-metal', 'tenstorrent/tt-stitch']
        
        for repo in repos:
            try:
                url = (
                    f"https://api.github.com/search/issues"
                    f"?q=repo:{repo}+label:bounty+is:issue+state:open"
                    f"&sort=updated&order=desc&per_page=30"
                )
                r = requests.get(
                    url,
                    headers={"Accept": "application/vnd.github.v3+json"},
                    timeout=10,
                )
                
                if r.status_code == 200:
                    data = r.json()
                    items = data.get('items', [])
                    print(f"  Found {len(items)} issues in {repo}")
                    
                    for issue in items:
                        issue_url = issue.get('html_url', '')
                        if issue_url in self.seen_issues:
                            continue
                        self.seen_issues.add(issue_url)
                        
                        title = issue.get('title', '')
                        body = issue.get('body', '') or ''
                        amount = self._extract_bounty_amount(title, body)
                        
                        if amount > 0:
                            bounty = {
                                'id': f"{repo}/{issue.get('number', 0)}",
                                'repo': repo,
                                'number': issue.get('number', 0),
                                'title': title,
                                'amount': amount,
                                'url': issue_url,
                                'state': 'open',
                                'created': issue.get('created_at', ''),
                                'updated': issue.get('updated_at', ''),
                                'author': issue.get('user', {}).get('login', ''),
                                'comments': issue.get('comments', 0),
                                'description': body[:500] if body else '',
                                'type': 'tenstorrent',
                            }
                            self.bounties.append(bounty)
                            print(
                                f"    🔥 {repo}#{issue.get('number')}:"
                                f" ${amount:,} - {title[:60]}"
                            )
            except Exception as e:
                print(f"  Error scanning {repo}: {str(e)[:200]}")

    def scan_daily_bug_bounties(self):
        """Scan the dailybugbounties repo."""
        print("Scanning dailybugbounties repository...")
        
        try:
            r = requests.get(
                'https://raw.githubusercontent.com/krishi-shah/dailybugbounties/main/data/bounties.json',
                timeout=10,
            )
            
            if r.status_code == 200:
                data = r.json()
                bounties = data if isinstance(data, list) else data.get('bounties', [])
                print(f"  Found {len(bounties)} entries")
                
                for bounty in bounties[:50]:
                    if not isinstance(bounty, dict):
                        continue
                    
                    url = bounty.get('url', '')
                    if not url or url in self.seen_issues:
                        continue
                    self.seen_issues.add(url)
                    
                    title = bounty.get('title', 'Unknown bounty')
                    amount = bounty.get('reward', bounty.get('amount', 0))
                    repo = bounty.get('source', bounty.get('repo', 'unknown'))
                    
                    if not amount or amount == 0:
                        amount = self._extract_bounty_amount(title)
                    
                    if amount > 100:
                        bounty_obj = {
                            'id': f"daily/{title[:50].replace(' ', '_')}",
                            'repo': repo,
                            'number': bounty.get('issue_id', 0),
                            'title': title,
                            'amount': int(amount),
                            'url': url,
                            'state': bounty.get('state', 'open'),
                            'created': bounty.get('date', ''),
                            'updated': bounty.get('date', ''),
                            'author': bounty.get('author', 'unknown'),
                            'comments': bounty.get('comments', 0),
                            'description': bounty.get('description', ''),
                            'type': 'daily',
                        }
                        self.bounties.append(bounty_obj)
                        print(f"    🔥 {repo}: ${int(amount):,} - {title[:60]}")
        except Exception as e:
            print(f"  Error scanning dailybugbounties: {str(e)[:200]}")

    def scan_hackerone(self):
        """Scan HackerOne for high-value bug bounties."""
        print("Scanning HackerOne bug bounties...")
        
        programs = [
            {'name': 'github', 'url': 'https://hackerone.com/github'},
            {'name': 'cloudflare', 'url': 'https://hackerone.com/cloudflare'},
            {'name': 'mozilla', 'url': 'https://hackerone.com/mozilla'},
            {'name': 'automattic', 'url': 'https://hackerone.com/automattic'},
            {'name': 'shopify', 'url': 'https://hackerone.com/shopify'},
            {'name': 'brave', 'url': 'https://hackerone.com/brave'},
        ]
        
        for program in programs:
            try:
                url = f"https://hackerone.com/api/v2/{program['name']}"
                r = requests.get(url, timeout=10)
                
                if r.status_code == 200:
                    data = r.json()
                    name = data.get('name', program['name'])
                    max_bounty = data.get('max_bounty', 0)
                    
                    if max_bounty and max_bounty > 10_000:
                        bounty_obj = {
                            'id': f"hackerone/{name}",
                            'repo': f"hackerone/{name}",
                            'number': 0,
                            'title': f'HackerOne: {name}',
                            'amount': int(max_bounty),
                            'url': program['url'],
                            'state': 'open',
                            'created': datetime.now(timezone.utc).isoformat(),
                            'updated': datetime.now(timezone.utc).isoformat(),
                            'author': 'hackerone',
                            'comments': 0,
                            'description': f'Max bounty: ${int(max_bounty):,} - {name}',
                            'type': 'hackerone',
                        }
                        self.bounties.append(bounty_obj)
                        print(f"    🔥 {name}: up to ${int(max_bounty):,}")
            except Exception as e:
                print(f"  Error scanning {program['name']}: {str(e)[:200]}")

    def scan_all(self):
        """Run all scans and return results."""
        print("=== Starting Bounty Scan ===")
        print(f"Time: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}")
        
        self.scan_tenstorrent()
        self.scan_daily_bug_bounties()
        self.scan_hackerone()
        
        self.bounties.sort(key=lambda x: x['amount'], reverse=True)
        self.save_results()
        
        print(f"\n=== Scan Complete ===")
        print(f"Total bounties found: {len(self.bounties)}")
        
        if self.bounties:
            print("\nTop 5 bounties:")
            for i, b in enumerate(self.bounties[:5]):
                print(f"  {i+1}. ${b['amount']:,} - {b['title'][:60]}")
                print(f"     {b['url']}")
        
        return self.bounties

    def save_results(self):
        """Save scan results to /tmp."""
        os.makedirs('/tmp', exist_ok=True)
        
        with open('/tmp/bounty_scan_results.json', 'w') as f:
            json.dump({
                'scanned_at': datetime.now(timezone.utc).isoformat(),
                'total_bounties': len(self.bounties),
                'bounties': self.bounties,
                'seen_issues': list(self.seen_issues)[:100],
            }, f, indent=2)
        
        high_value = [b for b in self.bounties if b['amount'] >= 500]
        with open('/tmp/new_bounties.json', 'w') as f:
            json.dump(high_value, f, indent=2)
        
        with open('/tmp/bounty_scan_summary.json', 'w') as f:
            json.dump({
                'scanned_at': datetime.now(timezone.utc).isoformat(),
                'total': len(self.bounties),
                'high_value_count': len(high_value),
                'top_bounties': self.bounties[:10] if self.bounties else [],
            }, f, indent=2)


def main():
    scanner = BountyScanner()
    scanner.scan_all()


if __name__ == '__main__':
    main()
