from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from google.oauth2 import service_account
from googleapiclient.discovery import build
import os

app = FastAPI(title="DriveStream API")

# Allow CORS for local testing
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Google Drive API setup
SCOPES = ['https://www.googleapis.com/auth/drive.readonly']
SERVICE_ACCOUNT_FILE = 'service_account.json'  # User will need to provide this
FOLDER_ID = os.environ.get('DRIVE_FOLDER_ID', '')  # The ID of the folder containing movies

def get_drive_service():
    if not os.path.exists(SERVICE_ACCOUNT_FILE):
        raise Exception(f"Service account file '{SERVICE_ACCOUNT_FILE}' not found.")
    
    creds = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE, scopes=SCOPES)
    
    service = build('drive', 'v3', credentials=creds)
    return service, creds

@app.get("/")
def read_root():
    return {"status": "DriveStream API is running"}

@app.get("/movies")
def list_movies():
    """Returns a list of video files from the specified Google Drive folder."""
    if not FOLDER_ID:
        raise HTTPException(status_code=500, detail="DRIVE_FOLDER_ID not set.")
    
    try:
        service, _ = get_drive_service()
        
        # Query for video files in the specific folder
        query = f"'{FOLDER_ID}' in parents and mimeType contains 'video/' and trashed = false"
        
        results = service.files().list(
            q=query,
            pageSize=100,
            fields="nextPageToken, files(id, name, mimeType, thumbnailLink)",
            supportsAllDrives=True,
            includeItemsFromAllDrives=True
        ).execute()
        
        files = results.get('files', [])
        return {"movies": files}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/movies/{file_id}/stream")
def get_stream_url(file_id: str):
    """Returns the direct stream URL and the OAuth token required to play it."""
    try:
        _, creds = get_drive_service()
        
        # Ensure credentials are fresh to get a valid token
        import google.auth.transport.requests
        request = google.auth.transport.requests.Request()
        creds.refresh(request)
        
        stream_url = f"https://www.googleapis.com/drive/v3/files/{file_id}?alt=media"
        
        return {
            "stream_url": stream_url,
            "access_token": creds.token
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
