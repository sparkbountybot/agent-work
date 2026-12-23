#!/usr/bin/env python3
"""Sync agent-work queue to Google Sheets using OAuth."""
import json
import sys
import os
from datetime import datetime, timezone
from pathlib import Path

try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    HAS_GOOGLE = True
except ImportError:
    HAS_GOOGLE = False
    print("Missing Google libraries. Install:")
    print("  pip3 install --break-system-packages google-api-python-client google-auth-httplib2 google-auth-oauthlib")
    print("\nRunning in dry-run mode...")

# Paths: base is agent-work/, creds live in .hermes/
BASE_DIR = Path(__file__).resolve().parent.parent
# Auth files live in /sandbox/.hermes/ (not in agent-work/)
HERMES_DIR = BASE_DIR.parent / ".hermes"
CREDENTIALS_PATH = HERMES_DIR / "google_token.json"
CLIENT_SECRET_PATH = HERMES_DIR / "google_client_secret.json"

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def get_credentials():
    """Get or refresh Google Sheets credentials."""
    if CLIENT_SECRET_PATH.exists() and CREDENTIALS_PATH.exists():
        try:
            creds = Credentials.from_authorized_file(str(CREDENTIALS_PATH))
            if creds.valid:
                print("Loaded valid credentials.")
                return creds
        except Exception:
            pass

        # Try building from raw token (old format)
        try:
            with open(CREDENTIALS_PATH) as f:
                tok_data = json.load(f)
            token = tok_data.get("token", "")
            refresh_token = tok_data.get("refresh_token", "")
            if token and refresh_token:
                client_info = json.loads(open(CLIENT_SECRET_PATH).read())["installed"]
                from google.oauth2 import credentials as gcreds
                creds = gcreds.Credentials(
                    token=token,
                    refresh_token=refresh_token,
                    client_id=client_info["client_id"],
                    client_secret=client_info["client_secret"],
                    token_uri=client_info.get("token_uri", "https://oauth2.googleapis.com/token"),
                )
                print("Built credentials from raw token file.")
                if creds.valid:
                    return creds
        except Exception as e:
            print(f"Raw token build failed: {e}")

    print("No valid credentials found. Re-authentication needed.")
    print("In headless mode, run: python sync.py --reauth (opens browser)")
    return None


def get_sheets_service(creds):
    """Build Google Sheets API service."""
    return build("sheets", "v4", credentials=creds)


def open_existing_sheet(sheets_service, spreadsheet_id):
    """Open existing sheet or create new one if not found."""
    try:
        sheet = sheets_service.spreadsheets().get(spreadsheetId=spreadsheet_id).execute()
        title = sheet.get("properties", {}).get("title", "Unknown")
        print(f"Using existing sheet: {title} (ID: {spreadsheet_id})")
        return sheet
    except HttpError as e:
        print(f"Existing sheet not accessible: {e}")
        return None


def create_new_sheet(sheets_service, sheet_name):
    """Create a new spreadsheet."""
    body = {"properties": {"title": sheet_name}}
    sheet = sheets_service.spreadsheets().create(body=body).execute()
    sheet_id = sheet.get("spreadsheetId")
    print(f"Created new sheet: {sheet_id}")
    return sheet


def write_headers(sheets_service, spreadsheet_id, headers):
    """Write column headers to row 1."""
    body = {"values": [headers]}
    sheets_service.spreadsheets().values().update(
        spreadsheetId=spreadsheet_id,
        range="A1:" + chr(ord("A") + len(headers) - 1) + "1",
        valueInputOption="USER_ENTERED",
        body=body,
    ).execute()


def update_sheet_data(sheets_service, spreadsheet_id, values):
    """Append/overwrite data rows."""
    if not values:
        return
    range_str = f"A1:I{len(values)}"
    body = {"values": values}
    sheets_service.spreadsheets().values().update(
        spreadsheetId=spreadsheet_id,
        range=range_str,
        valueInputOption="USER_ENTERED",
        body=body,
    ).execute()


def sync_to_sheet(config, tasks, creds):
    """Sync bounty tasks to Google Sheets, appending only new/dirty rows."""
    spreadsheet_id = config.get("sheet_id")
    headers = [
        "Bounty ID", "Title", "Reward", "Platform", "Status",
        "PR/Issue Link", "Benchmark", "Last Updated", "Assignee",
    ]

    service = get_sheets_service(creds)

    # Open or create sheet
    if spreadsheet_id:
        sheet = open_existing_sheet(service, spreadsheet_id)
        if sheet:
            sheet_id = spreadsheet_id
        else:
            sheet = create_new_sheet(service, config.get("sheet_name", "Bounty Tracker"))
            sheet_id = sheet.get("spreadsheetId")
            config["sheet_id"] = sheet_id
            with open(str(BASE_DIR / "gsuite_tracker" / "config.json"), "w") as f:
                json.dump(config, f, indent=2)
    else:
        sheet = create_new_sheet(service, config.get("sheet_name", "Bounty Tracker"))
        sheet_id = sheet.get("spreadsheetId")
        config["sheet_id"] = sheet_id
        with open(str(BASE_DIR / "gsuite_tracker" / "config.json"), "w") as f:
            json.dump(config, f, indent=2)

    # Write headers
    write_headers(service, sheet_id, headers)

    # Gather bounty tasks
    bounty_tasks = [t for t in tasks if t.get("task_type") == "bounty"]
    if not bounty_tasks:
        print("No bounty tasks found.")
        return

    rows = []
    for task in bounty_tasks:
        row = [
            task.get("task_id", ""),
            task.get("title", ""),
            task.get("params", {}).get("reward", ""),
            task.get("params", {}).get("platform", ""),
            task.get("status", "unknown"),
            task.get("params", {}).get("pr", ""),
            task.get("params", {}).get("benchmark_url", ""),
            datetime.now(timezone.utc).isoformat(),
            task.get("params", {}).get("assignee", ""),
        ]
        rows.append(row)

    update_sheet_data(service, sheet_id, rows)
    print(f"Synced {len(rows)} bounty tasks to sheet {sheet_id}")


def main():
    # Load config
    config_path = BASE_DIR / "gsuite_tracker" / "config.json"
    if not config_path.exists():
        print(f"Config not found: {config_path}")
        sys.exit(1)
    with open(config_path) as f:
        config = json.load(f)

    # Load queue from GitHub (since there's no local queue)
    # In a real setup this would read queue/index.json from the OpenClaw workspace
    # For now, pull from the repo's tracked bounties
    queue_path = BASE_DIR / "queue" / "index.json"
    if queue_path.exists():
        with open(queue_path) as f:
            data = json.load(f)
        tasks = data.get("tasks", [])
    else:
        # Fall back to scanned bounties + bounty report
        print("No local queue found, reading from bounty report...")
        report_path = BASE_DIR / "logs" / "bounty_report.json"
        if report_path.exists():
            with open(report_path) as f:
                report = json.load(f)
            bounties = report.get("new_bounties", [])
            tasks = []
            for b in bounties:
                tasks.append({
                    "task_id": b.get("issue", ""),
                    "title": b.get("title", ""),
                    "task_type": "bounty",
                    "status": "unclaimed",
                    "params": {
                        "reward": b.get("reward", ""),
                        "platform": b.get("repo", ""),
                    }
                })
            print(f"Loaded {len(tasks)} bounties from report")
        else:
            print("No queue or bounty report found — dry run only")
            tasks = []

    print(f"Total tasks: {len(tasks)}")

    # Get credentials and sync
    creds = get_credentials()
    if not creds:
        print("\n=== DRY RUN: Would sync these bounties ===")
        for t in tasks:
            if t.get("task_type") == "bounty":
                print(f"  {t.get('task_id')} - {t.get('title')} - {t.get('params',{}).get('reward','?')}")
        return

    sync_to_sheet(config, tasks, creds)


if __name__ == "__main__":
    main()
