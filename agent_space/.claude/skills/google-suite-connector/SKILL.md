---
name: google-suite-connector
description: "CRUD operations for Google Drive, Docs, Sheets, and Slides. Use when integrating with Google Workspace."
---

# Google Suite Connector

CRUD operations for Google Drive, Docs, Sheets, Slides.

## Setup

### Credentials
Store in `config/office_credentials.json`:
```json
{
  "type": "service_account",
  "project_id": "...",
  "private_key": "...",
  ...
}
```

### Python Libraries
```bash
pip install gspread google-auth google-api-python-client
```

## Google Sheets (gspread)

### Connect
```python
import gspread
from google.oauth2.service_account import Credentials

scopes = ['https://www.googleapis.com/auth/spreadsheets']
creds = Credentials.from_service_account_file('config/office_credentials.json', scopes=scopes)
gc = gspread.authorize(creds)
```

### Read/Write
```python
# Open
sheet = gc.open('Spreadsheet Name').sheet1

# Read
all_values = sheet.get_all_values()
cell_value = sheet.acell('A1').value

# Write
sheet.update('A1', 'New Value')
sheet.append_row(['Col1', 'Col2', 'Col3'])
```

## Google Docs

### Using API
```python
from googleapiclient.discovery import build

service = build('docs', 'v1', credentials=creds)

# Create document
doc = service.documents().create(body={'title': 'New Doc'}).execute()
doc_id = doc['documentId']

# Insert text
requests = [{'insertText': {'location': {'index': 1}, 'text': 'Hello World'}}]
service.documents().batchUpdate(documentId=doc_id, body={'requests': requests}).execute()
```

## Google Drive

```python
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

drive = build('drive', 'v3', credentials=creds)

# Upload file
media = MediaFileUpload('file.pdf', mimetype='application/pdf')
file = drive.files().create(body={'name': 'file.pdf'}, media_body=media).execute()

# List files
results = drive.files().list(pageSize=10).execute()
```

## Permissions

Before editing shared docs:
1. Check current permissions
2. Verify you have write access
3. Avoid overwriting collaborative work
