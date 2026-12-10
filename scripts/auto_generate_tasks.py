#!/usr/bin/env python3
"""Auto-generate bounty tasks from scan results."""
import json
import os
from datetime import datetime, timezone

def generate_task(bounty, task_id):
    """Generate a task file for a bounty."""
    task_file = f"TASK-{task_id:03d}_{bounty['repo'].split('/')[-1]}_{bounty['number']}.md" if bounty['number'] else f"TASK-{task_id:03d}_{bounty['repo'].split('/')[-1]}_bounty.md"
    
    task = f'''# TASK-{task_id}: {bounty['title']}

---
id: TASK-{task_id}
status: pending
priority: {'critical' if bounty['amount'] >= 1000 else 'high' if bounty['amount'] >= 500 else 'medium'}
type: bounty
bounty_url: "{bounty['url']}"
bounty_amount: "${bounty['amount']:,}"
bounty_source: "{bounty['repo']}"
---

## What to do
Work on bounty: {bounty['title']}

## Bounty Details
- **Amount**: ${bounty['amount']:,}
- **URL**: {bounty['url']}
- **Source**: {bounty['repo']}
- **State**: {bounty['state']}

## Technical Requirements
Read the bounty issue to understand:
1. What the bounty is for
2. Acceptance criteria
3. Technical specifications
4. How to claim the bounty

## Commands to Execute
```powershell
# 1. Clone the target repo (if applicable)
git clone "https://$env:TT_METAL_PAT@github.com/{bounty['repo'].split('/')[0]}/{bounty['repo'].split('/')[1]}.git" "$HOME\\{bounty['repo'].split('/')[1]}"

# 2. Create branch for bounty work
cd "$HOME\\{bounty['repo'].split('/')[1]}"
git checkout -b bounty-{task_id}

# 3. Implement the fix/feature
# Read bounty issue for specific requirements

# 4. Test and compile

# 5. Push and create PR
git add -A
git commit -m "Bounty submission for {bounty['title']}"
git push origin bounty-{task_id}

# 6. Create PR via GitHub API (if applicable)
```

## Expected Result
- PR created linking to bounty {bounty['url']}
- All acceptance criteria met
- PR mentions bounty in description

## Report Back
Save result to `results/TASK-{task_id}_result.json`
'''
    return task_file, task

def main():
    """Generate tasks for bounties not already in tasks/."""
    with open('/tmp/new_bounties.json', 'r') as f:
        bounties = json.load(f)
    
    existing_tasks = set()
    tasks_dir = '/sandbox/agent-work/tasks'
    if os.path.exists(tasks_dir):
        for f in os.listdir(tasks_dir):
            if f.startswith('TASK-'):
                existing_tasks.add(f)
    
    new_tasks = []
    for i, b in enumerate(bounties):
        task_num = i + 1
        task_file, task_content = generate_task(b, task_num)
        
        if task_file not in existing_tasks:
            task_path = os.path.join(tasks_dir, task_file)
            with open(task_path, 'w') as f:
                f.write(task_content)
            
            new_tasks.append({
                'task_id': f"TASK-{task_num}",
                'task_file': task_file,
                'title': b['title'],
                'amount': b['amount'],
                'url': b['url']
            })
    
    print(f"Generated {len(new_tasks)} new task files")
    for t in new_tasks:
        print(f"  {t['task_id']}: ${t['amount']:,} — {t['title'][:60]}")

if __name__ == '__main__':
    main()
