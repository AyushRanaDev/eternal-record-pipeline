import os
import json
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

# The scope needed to upload videos to YouTube
SCOPES = ['https://www.googleapis.com/auth/youtube.upload']

def main():
    creds = None
    
    if os.path.exists('token.json'):
        try:
            creds = Credentials.from_authorized_user_file('token.json', SCOPES)
        except Exception as e:
            print(f"Error reading existing token.json, forcing re-auth: {e}")

    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                print("Attempting to refresh existing token...")
                creds.refresh(Request())
            except Exception as e:
                print(f"Refresh failed: {e}. Forcing interactive login.")
                creds = None
        
        if not creds:
            if not os.path.exists('youtube_credentials.json'):
                print("ERROR: File 'youtube_credentials.json' not found in the project root.")
                print("Note: I see a 'client_secret.json' in your folder. If this is your YouTube API")
                print("client secret, please rename it to 'youtube_credentials.json'.")
                return

            print("Starting local web server for authentication...")
            try:
                flow = InstalledAppFlow.from_client_secrets_file(
                    'youtube_credentials.json', SCOPES)
                # Opens a browser window automatically
                creds = flow.run_local_server(port=0)
            except Exception as e:
                print(f"Error during OAuth flow: {e}")
                return

        # Save the credentials for the next run
        print("\nSaving new tokens to token.json...")
        with open('token.json', 'w') as token:
            token.write(creds.to_json())

    # Print the contents of the token so the user can easily copy it
    print("\n=======================================================")
    print("      SUCCESS: Authentication Complete")
    print("=======================================================")
    print("Copy the entire JSON block below and paste it as the")
    print("value for your YOUTUBE_AUTH_TOKEN GitHub Secret:")
    print("-------------------------------------------------------\n")
    
    with open('token.json', 'r') as f:
        print(f.read())
        
    print("\n-------------------------------------------------------")

if __name__ == '__main__':
    main()
