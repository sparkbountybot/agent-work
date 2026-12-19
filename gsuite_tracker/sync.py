
#!/usr/bin/env python3
"""Sync agent-work queue to Google Sheets"""
import json, sys
from datetime import datetime

try:
    import gspread
    from google.oauth2.service_account import Credentials
    HAS_GC = True
except ImportError:
    HAS_GC = False
    print("Warning: gspread not installed. Running in dry-run mode.")

def load_config(path='gsuite_tracker/config.json'):
    with open(path) as f:
        return json.load(f)

def load_tasks(source='queue/index.json'):
    with open(source) as f:
        data = json.load(f)
    return data.get('tasks', [])

def sync_to_sheet(config, tasks, dry_run=True):
    if dry_run:
        print("=== DRY RUN - What would be written ===")
    
    for task in tasks:
        if task.get('task_type') != 'bounty':
            continue
            
        row = [
            task.get('task_id', ''),
            task.get('title', ''),
            task.get('params', {}).get('reward', ''),
            task.get('params', {}).get('platform', ''),
            task.get('status', 'unknown'),
            task.get('params', {}).get('pr', ''),
            task.get('params', {}).get('benchmark_results_url', ''),
            datetime.now().isoformat(),
            task.get('params', {}).get('assignee', '')
        ]
        
        if dry_run:
            print(f"[{row[4]}] {row[1]}")
            print(f"  Reward: {row[2]} | PR: {row[5]}")
        else:
            print(f"Would write: {row[1]} -> Sheet")


def main():
    config = load_config()
    tasks = load_tasks()
    print(f"Loaded {len(tasks)} tasks")
    sync_to_sheet(config, tasks, dry_run=True)
    print("\n=== Sync complete ===")

if name == 'main':
    main()
