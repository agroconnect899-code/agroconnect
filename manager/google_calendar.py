"""
Google Calendar API integration for creating Google Meet meetings
"""
from datetime import datetime, timedelta
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google.auth.exceptions import RefreshError
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from django.conf import settings
import os

# Allow OAuth lib to be flexible with scope changes (Google sometimes returns extra scopes)
os.environ['OAUTHLIB_RELAX_TOKEN_SCOPE'] = '1'


class GoogleCalendarService:
    """Service class to interact with Google Calendar API for web applications"""
    
    SCOPES = ['https://www.googleapis.com/auth/calendar']
    
    def __init__(self, credentials_path=None):
        """Initialize the Google Calendar service"""
        self.service = None
        self.credentials_path = credentials_path or os.path.join(
            os.path.dirname(__file__), 'credentials', 'google_calendar_credentials.json'
        )
        self.token_path = os.path.join(os.path.dirname(__file__), 'credentials', 'token.json')
    
    def get_authorization_url(self, redirect_uri):
        """
        Generate authorization URL for web OAuth flow
        
        Args:
            redirect_uri (str): The callback URL where Google will redirect after auth
            
        Returns:
            str: Authorization URL to redirect user to
        """
        from google_auth_oauthlib.flow import Flow
        from django.conf import settings
        
        # Build client config from settings instead of JSON file
        client_config = {
            "web": {
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [redirect_uri]
            }
        }
        
        flow = Flow.from_client_config(
            client_config=client_config,
            scopes=self.SCOPES,
            redirect_uri=redirect_uri
        )
        
        authorization_url, state = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            prompt='consent'
        )
        
        return authorization_url, state
    
    def authenticate_from_code(self, code, redirect_uri):
        """
        Complete OAuth flow using authorization code
        
        Args:
            code (str): Authorization code from Google OAuth callback
            redirect_uri (str): The same redirect URI used in authorization
            
        Returns:
            bool: True if successful, False otherwise
        """
        from google_auth_oauthlib.flow import Flow
        from django.conf import settings
        import json
        
        try:
            # Build client config from settings
            client_config = {
                "web": {
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [redirect_uri]
                }
            }
            
            flow = Flow.from_client_config(
                client_config=client_config,
                scopes=self.SCOPES,
                redirect_uri=redirect_uri
            )
            
            flow.fetch_token(code=code)
            
            # Save credentials to token.json
            creds = flow.credentials
            token_data = {
                'token': creds.token,
                'refresh_token': creds.refresh_token,
                'token_uri': creds.token_uri,
                'client_id': creds.client_id,
                'client_secret': creds.client_secret,
                'scopes': creds.scopes
            }
            
            # Create credentials directory if it doesn't exist
            os.makedirs(os.path.dirname(self.token_path), exist_ok=True)
            
            with open(self.token_path, 'w') as token_file:
                json.dump(token_data, token_file)
            
            self.service = build('calendar', 'v3', credentials=creds)
            return True
            
        except Exception as e:
            print(f"Authentication error: {e}")
            return False
    
    def authenticate(self):
        """Authenticate using saved token"""
        import json
        
        creds = None
        
        # Load existing credentials if available
        if os.path.exists(self.token_path):
            try:
                with open(self.token_path, 'r') as token_file:
                    token_data = json.load(token_file)
                
                creds = Credentials(
                    token=token_data.get('token'),
                    refresh_token=token_data.get('refresh_token'),
                    token_uri=token_data.get('token_uri'),
                    client_id=settings.GOOGLE_CLIENT_ID, # Use ID from settings
                    client_secret=settings.GOOGLE_CLIENT_SECRET, # Use secret from settings
                    scopes=token_data.get('scopes')
                )
                
                # Check if client_id has changed in settings
                if token_data.get('client_id') != settings.GOOGLE_CLIENT_ID:
                    print("Client ID mismatch detected. Deleting token file to force re-auth.")
                    if os.path.exists(self.token_path):
                        os.remove(self.token_path)
                    return False
                    
            except Exception as e:
                print(f"Error loading token: {e}")
                return False
        
        # If credentials are invalid or don't exist
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                    # Save refreshed token
                    token_data = {
                        'token': creds.token,
                        'refresh_token': creds.refresh_token,
                        'token_uri': creds.token_uri,
                        'client_id': settings.GOOGLE_CLIENT_ID, # Store updated ID
                        'client_secret': settings.GOOGLE_CLIENT_SECRET, # Store updated secret
                        'scopes': creds.scopes
                    }
                    with open(self.token_path, 'w') as token_file:
                        json.dump(token_data, token_file)
                except RefreshError:
                    print("Token expired or revoked. Deleting invalid token file.")
                    if os.path.exists(self.token_path):
                        os.remove(self.token_path)
                    return False
                except Exception as e:
                    print(f"Token refresh error: {e}")
                    # If it's an invalid_grant error (often comes as a general exception depending on library version)
                    if 'invalid_grant' in str(e):
                        print("Invalid grant detected. Deleting token file.")
                        if os.path.exists(self.token_path):
                            os.remove(self.token_path)
                    return False
            else:
                print("No valid credentials available. Please authorize first.")
                return False
        
        try:
            self.service = build('calendar', 'v3', credentials=creds)
            return True
        except Exception as e:
            print(f"Service creation error: {e}")
            return False
    
    def _get_calendar_id(self):
        """Get the primary calendar ID or fallback to the first available one"""
        try:
            # First try to find the primary calendar
            calendar_list = self.service.calendarList().list().execute()
            for calendar_entry in calendar_list.get('items', []):
                 if calendar_entry.get('primary'):
                     return calendar_entry['id']
            
            # If no primary, return the first one
            if calendar_list.get('items'):
                return calendar_list['items'][0]['id']
                
            return 'primary' # Fallback
            
        except Exception as e:
            print(f"Error fetching calendar list: {e}")
            return 'primary'

    def create_meet_event(self, title, description, start_time, duration_minutes, attendee_emails):
        """
        Create a Google Calendar event with Google Meet link
        
        Args:
            title (str): Meeting title
            description (str): Meeting description
            start_time (datetime): Meeting start time
            duration_minutes (int): Meeting duration in minutes
            attendee_emails (list): List of attendee email addresses
            
        Returns:
            dict: Event data with 'meet_link' and 'event_id' or None if failed
        """
        if not self.service:
            if not self.authenticate():
                return None
        
        end_time = start_time + timedelta(minutes=duration_minutes)
        
        event = {
            'summary': title,
            'description': description,
            'start': {
                'dateTime': start_time.isoformat(),
                'timeZone': 'Asia/Kolkata',  # Indian timezone
            },
            'end': {
                'dateTime': end_time.isoformat(),
                'timeZone': 'Asia/Kolkata',
            },
            # intentionally NOT adding attendees to force "Ask to Join" behavior
            # 'attendees': [{'email': email} for email in attendee_emails],
            'conferenceData': {
                'createRequest': {
                    'requestId': f"meet-{int(start_time.timestamp())}",
                    'conferenceSolutionKey': {'type': 'hangoutsMeet'}
                }
            },
            'reminders': {
                'useDefault': False,
                'overrides': [
                    {'method': 'popup', 'minutes': 30},  # 30 minutes before
                ],
            },
        }
        
        try:
            calendar_id = self._get_calendar_id()
            created_event = self.service.events().insert(
                calendarId=calendar_id,
                body=event,
                conferenceDataVersion=1,
                sendUpdates='none'  # Don't send Google emails (we send our own)
            ).execute()
            
            # Extract Google Meet link
            meet_link = created_event.get('hangoutLink', '')
            event_id = created_event.get('id', '')
            
            return {
                'meet_link': meet_link,
                'event_id': event_id,
                'event_data': created_event
            }
            
        except HttpError as error:
            print(f"An error occurred: {error}")
            return None
    
    def update_meet_event(self, event_id, title=None, description=None, start_time=None, duration_minutes=None):
        """Update an existing calendar event"""
        if not event_id:
            print("No event ID provided for update. Skipping API call.")
            return False
            
        if not self.service:
            if not self.authenticate():
                return False
        
        try:
            calendar_id = self._get_calendar_id()
            # Get existing event
            event = self.service.events().get(calendarId=calendar_id, eventId=event_id).execute()
            
            # Update fields if provided
            if title:
                event['summary'] = title
            if description:
                event['description'] = description
            if start_time and duration_minutes:
                end_time = start_time + timedelta(minutes=duration_minutes)
                event['start'] = {
                    'dateTime': start_time.isoformat(),
                    'timeZone': 'Asia/Kolkata',
                }
                event['end'] = {
                    'dateTime': end_time.isoformat(),
                    'timeZone': 'Asia/Kolkata',
                }
            
            # Update the event
            updated_event = self.service.events().update(
                calendarId=calendar_id,
                eventId=event_id,
                body=event,
                sendUpdates='all'
            ).execute()
            
            return True
            
        except HttpError as error:
            print(f"An error occurred: {error}")
            return False
    
    def cancel_meet_event(self, event_id):
        """Cancel a calendar event"""
        if not event_id:
            print("No event ID provided for cancellation. Skipping API call.")
            return True # Consider it "cancelled" if it was never created on Google
            
        if not self.service:
            if not self.authenticate():
                return False
        
        try:
            calendar_id = self._get_calendar_id()
            self.service.events().delete(
                calendarId=calendar_id,
                eventId=event_id,
                sendUpdates='all'  # Notify attendees
            ).execute()
            return True
            
        except HttpError as error:
            print(f"An error occurred: {error}")
            return False


# Simplified version without Google API (for development/testing)
class SimpleGoogleMeetService:
    """Simplified service that generates fake Google Meet links for testing"""
    
    @staticmethod
    def create_meet_event(title, description, start_time, duration_minutes, attendee_emails):
        """Create a fake Google Meet link for testing"""
        import random
        import string
        
        # Generate a random meeting code
        meet_code = ''.join(random.choices(string.ascii_lowercase + string.digits, k=10))
        meet_link = f"https://meet.google.com/{meet_code[:3]}-{meet_code[3:7]}-{meet_code[7:]}"
        
        return {
            'meet_link': meet_link,
            'event_id': f"fake-event-{int(start_time.timestamp())}",
            'event_data': {
                'summary': title,
                'description': description,
                'start': start_time.isoformat(),
            }
        }
    
    @staticmethod
    def cancel_meet_event(event_id):
        """Fake cancel operation"""
        return True
