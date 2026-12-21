import json, subprocess, os, sys
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen

BASE = Path('/tmp/agent-work-exists')

def get_pr_status():
    pat = ''
    try:
        with open(os.path.expanduser('~/.git-credentials')) as f:
            for line in f:
                if '@' in line and 'github' in line:
                    pat = line.split('://')[1].split('@')[0].split(':')[1]
                    break
    except Exception:
        pass
    
    req = Request('https://api.github.com/repos/tenstorrent/tt-metal/pulls/69291')
    req.add_header('Authorization', 'token ' + pat)
    try:
        with urlopen(req) as resp:
            data = json.loads(resp.read().decode())
        return {
            'state': data.get('state', 'unknown'),
            'merged': data.get('merged', False),
            'checks': data.get('mergeable_state', 'unknown'),
            'review': 'approve' if data.get('unreviewed_reviews_count', 0) == 0 else 'pending'
        }
    except Exception as e:
        return {'state': 'error', 'merged': False, 'checks': str(e), 'review': 'pending'}

def log_status(status):
    log_path = BASE / 'pr69291_status.log'
    line = '%s | %s | merged=%s | checks=%s | review=%s' % (
        datetime.now().isoformat(), status['state'], status['merged'],
        status['checks'], status['review'])
    with open(log_path, 'a') as f:
        f.write(line + chr(10))
    return line


def update_queue_if_merged(status):
    if status['merged']:
        queue_path = BASE / 'queue' / 'index.json'
        with open(queue_path) as f:
            data = json.load(f)
        
        updated = False
        for t in data['tasks']:
            tid = t.get('task_id', '')
            if 'welford' in tid:
                t['status'] = 'merged'
                t['merged_at'] = datetime.now().isoformat()
                updated = True
                print('Updated: ' + tid + ' -> merged')
        
        if updated:
            with open(queue_path, 'w') as f:
                json.dump(data, f, indent=2)
            
            try:
                subprocess.run(['git', 'add', 'queue/index.json'], cwd=BASE, check=True, capture_output=True)
                subprocess.run(['git', 'commit', '-m', 'update: Welford PR merged'], cwd=BASE, check=True, capture_output=True)
                subprocess.run(['git', 'push', 'origin', 'main'], cwd=BASE, check=True, capture_output=True)
                print('Pushed to repo')
            except Exception as e:
                print('Git error: ' + str(e))
        
        return 'PR MERGED AND UPDATED'
    return None

def main():
    status = get_pr_status()
    log_msg = log_status(status)
    print(log_msg)
    
    alert = update_queue_if_merged(status)
    if alert:
        print(alert)

if name == 'main':
    main()
