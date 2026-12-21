TASK-012: Set up daily GSuite sync cron


id: TASK-012
status: pending
priority: medium


What to do
Set up a daily cron job that runs the GSuite bounty tracker sync.

Step 1: Test the cron script first
bash
cd /tmp/agent-work-exists
bash gsuite_tracker/cron_sync.sh

Verify it runs without errors and updates the sheet.

Step 2: Add to crontab
bash
Run daily at 9am and 6pm
crontab -e

Add these lines:

0 9 * * * /home/spark/tt-metal/gsuite_tracker/cron_sync.sh >> /tmp/gsuite_sync.log 2>&1
0 18 * * * /home/spark/tt-metal/gsuite_tracker/cron_sync.sh >> /tmp/gsuite_sync.log 2>&1


Step 3: Verify cron is running
bash
crontab -l
Check logs after run
cat /tmp/gsuite_sync.log


Expected result
- Cron job is active and runs twice daily
- Sheet stays in sync with agent-work queue
- Log file shows successful runs

Files modified
gsuite_tracker/cron_sync.sh (new)
crontab (updated)
