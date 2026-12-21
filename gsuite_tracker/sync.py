
#!/usr/bin/env python3
"""Sync agent-work queue to Google Sheets using OAuth"""
import json, sys, os
from datetime import datetime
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
    print("Missing google libraries. Install with:")
    print("  pip3 install --break-system-packages google-api-python-client google-auth-httplib2 google-auth-oauthlib")
    print("\nRunning in dry-run mode...")

BASE_DIR = Path(file).resolve().parent.parent
CREDENTIALS_PATH = BASE_DIR / "gsuite_tracker" / "token.json"
CLIENT_SECRET_PATH = BASE_DIR / "gsuite_tracker" / "client_secret.json"

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

def get_credentials():
    """Get or refresh Google credentials"""
    creds = None
    
    if CREDENTIALS_PATH.exists():
        creds = Credentials.from_authorized_file(str(CREDENTIALS_PATH))
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Refreshing token...")
            creds.refresh(Request())
        else:
            print("Opening browser for OAuth authorization...")
            print("Copy/paste the URL into your browser.")
            
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CLIENT_SECRET_PATH), SCOPES
            )
            creds = flow.run_local_server(port=0)
            print("Authorization successful!")
        
        with open(CREDENTIALS_PATH, "w") as token:
            token.write(creds.to_json())
            print(f"Saved credentials to {CREDENTIALS_PATH}")

    
    return creds

def create_or_open_sheet(sheets_service, sheet_name):
    """Create or find the bounty tracker sheet"""
    # Search for existing sheet
    response = sheets_service.spreadsheets().get(spreadsheetId="").execute()
    # If we get here, we have access — now create sheet if needed
    try:
        body = {
            "properties": {
                "title": sheet_name,
            }
        }
        sheets_service.spreadsheets().batchUpdate(
            spreadsheetId="DUMMY",  # We'll use create instead
            body=body
        ).execute()
    except:
        pass
    
    # Create new sheet
    body = {
        "properties": {
            "title": sheet_name,
        }
    }
    sheet = sheets_service.spreadsheets().create(body=body).execute()
    sheet_id = sheet.get("spreadsheetId")
    print(f"Created sheet with ID: {sheet_id}")
    return sheet_id, sheet_name

def sync_to_sheet(config, tasks, creds=None):
    """Write bounty tasks to Google Sheets"""
    
    if not HAS_GOOGLE or creds is None:
        print("\n=== DRY RUN - What would be written ===")
        for task in tasks:
            if task.get("task_type") != "bounty":
                continue
            row = [
                task.get("task_id", ""),
                task.get("title", ""),
                task.get("params", {}).get("reward", ""),
                task.get("params", {}).get("platform", ""),
                task.get("status", "unknown"),
                task.get("params", {}).get("pr", ""),
                task.get("params", {}).get("benchmark_url", ""),

                datetime.now().isoformat(),
                task.get("params", {}).get("assignee", "")
            ]
            print(f"[{row[4]}] {row[1]} | {row[2]} | PR: {row[5]}")
        return
    
    # Build Google Sheets API client
    service = build("sheets", "v4", credentials=creds)
    
    # Create sheet
    body = {
        "properties": {
            "title": config.get("sheet_name", "Bounty Tracker"),
        }
    }
    sheet = service.spreadsheets().create(body=body).execute()
    sheet_id = sheet.get("spreadsheetId")
    print(f"Created sheet with ID: {sheet_id}")
    
    # Save sheet_id to config
    config["sheet_id"] = sheet_id
    with open(str(BASE_DIR / "gsuite_tracker" / "config.json"), "w") as f:
        json.dump(config, f, indent=2)
    
    # Write headers
    headers = [
        "Bounty ID", "Title", "Reward", "Platform", "Status",
        "PR/Issue Link", "Benchmark", "Last Updated", "Assignee"
    ]
    values = [headers]
    
    # Write bounty tasks
    for task in tasks:
        if task.get("task_type") != "bounty":
            continue
        row = [
            task.get("task_id", ""),
            task.get("title", ""),
            task.get("params", {}).get("reward", ""),
            task.get("params", {}).get("platform", ""),
            task.get("status", "unknown"),
            task.get("params", {}).get("pr", ""),
            task.get("params", {}).get("benchmark_url", ""),
            datetime.now().isoformat(),
            task.get("params", {}).get("assignee", "")
        ]
        values.append(row)

    
    body = {
        "values": values
    }
    
    range_name = "A1:I" + str(len(values))
    service.spreadsheets().values().update(
        spreadsheetId=sheet_id,
        range=range_name,
        valueInputOption="USER_ENTERED",
        body=body
    ).execute()
    
    print(f"Written {len(values) - 1} bounty tasks to sheet {sheet_id}")

def main():
    # Load config
    config_path = BASE_DIR / "gsuite_tracker" / "config.json"
    with open(config_path) as f:
        config = json.load(f)
    
    # Load tasks from queue
    with open(str(BASE_DIR / "queue" / "index.json")) as f:
        data = json.load(f)
    tasks = data.get("tasks", [])
    print(f"Loaded {len(tasks)} tasks, {sum(1 for t in tasks if t.get('task_type') == 'bounty')} bounties")
    
    # Get credentials
    if HAS_GOOGLE:
        print("\nGetting Google credentials...")
        creds = get_credentials()
    else:
        creds = None
    
    # Sync
    sync_to_sheet(config, tasks, creds)

if name == "main":
    main()
