
#!/bin/bash
Check PR #69291 status and update tracker
cd /tmp/agent-work-exists

PAT=$(grep -m1 "http" ~/.git-credentials 2>/dev/null | sed 's|.://[^:]:||' | sed 's|@.*$||')

STATUS=$(curl -s -H "Authorization: token $PAT" https://api.github.com/repos/tenstorrent/tt-metal/pulls/69291 2>/dev/null | python3 -c "
import json, sys
d = json.load(sys.stdin)
state = d.get('state', 'unknown')
merged = d.get('merged', False)
checks = d.get('mergeable_state', 'unknown')
review_status = 'approve' if d.get('approving_required_revision_count', 0) == 0 and d.get('unreviewed_reviews_count', 0) == 0 else 'pending'
print(f'{state}|merged={merged}|checks={checks}|review={review_status}')
")

echo "$(date -I) | $STATUS" >> /tmp/pr69291_status.log
echo "$STATUS"

Parse status
IFS='|' read STATE MERGED CHECKS REVIEW <<< "$STATUS"

if [ "$MERGED" = "merged=True" ]; then
    echo " PR IS MERGED - CHECK BOUNTY PAYMENT " | tee -a /tmp/pr69291_status.log
    
    # Update Welford task status to "claimed" or "paid"
    python3 -c "
import json
with open('queue/index.json') as f:
    data = json.load(f)
for t in data['tasks']:
    if 'welford' in t.get('task_id', ''):
        t['status'] = 'merged'
        t['merged_at'] = '$(date -I)'
        print(f'Updated {t[\"task_id\"]} -> merged')
with open('queue/index.json', 'w') as f:
    json.dump(data, f, indent=2)
"
    
    # Also update the GSheet if needed
    # Push changes
    git add queue/index.json
    git commit -m "update: Welford PR merged" 2>&1 | grep -v "nothing to commit" || true
    git push origin main 2>&1 | grep -v "Everything up-to-date" || true
    
elif [ "$STATE" = "closed" ] && [ "$MERGED" != "merged=True" ]; then
    echo " PR CLOSED (not merged) - ACTION REQUIRED " | tee -a /tmp/pr69291_status.log
else
    echo "PR state: $STATE, checks: $CHECKS, review: $REVIEW"

fi
