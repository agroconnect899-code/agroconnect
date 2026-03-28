# OAuth views for Google Calendar
from django.shortcuts import redirect
from django.http import HttpResponse
from django.conf import settings
from .google_calendar import GoogleCalendarService
import traceback
import os

def google_calendar_authorize(request):
    """Initiate Google Calendar OAuth flow"""
    print("DEBUG: Accessed google_calendar_authorize view")
    if 'admin_id' not in request.session:
        print("DEBUG: No admin_id in session, redirecting to login")
        return redirect('login')
    
    try:
        print(f"DEBUG: Session admin_id: {request.session.get('admin_id')}")
        from django.conf import settings
        
        # Check if Google credentials are configured in settings
        if not hasattr(settings, 'GOOGLE_CLIENT_ID') or not hasattr(settings, 'GOOGLE_CLIENT_SECRET'):
            return HttpResponse("""
                <html>
                <head><title>Google Calendar Not Configured</title></head>
                <body style="font-family: Arial; padding: 50px; text-align: center;">
                    <h2 style="color: #f44336;">❌ Google Calendar API Not Configured</h2>
                    <p>Please add your Google Calendar credentials to <code>settings.py</code>:</p>
                    <pre style="background: #f5f5f5; padding: 15px; border-radius: 5px; text-align: left; display: inline-block;">
GOOGLE_CLIENT_ID = 'your-client-id.apps.googleusercontent.com'
GOOGLE_CLIENT_SECRET = 'your-client-secret'
                    </pre>
                    <p><a href="/manage/dashboard/" style="color: #4CAF50;">← Back to Dashboard</a></p>
                </body>
                </html>
            """, status=400)
        
        meet_service = GoogleCalendarService()
        
        # Build the redirect URI
        redirect_uri = request.build_absolute_uri('/manage/google-calendar-callback/')
        
        # Get authorization URL
        auth_url, state = meet_service.get_authorization_url(redirect_uri)
        
        # Save state in session for verification
        request.session['google_oauth_state'] = state
        
        # Redirect to Google's OAuth page
        return redirect(auth_url)
        
    except Exception as e:
        error_details = traceback.format_exc()
        print(f"OAuth Authorization Error: {str(e)}")
        print(error_details)
        
        return HttpResponse(f"""
            <html>
            <head><title>OAuth Error</title></head>
            <body style="font-family: Arial; padding: 50px;">
                <h2 style="color: #f44336;">Error Initiating OAuth</h2>
                <p><strong>Error:</strong> {str(e)}</p>
                <details>
                    <summary>Technical Details (Click to expand)</summary>
                    <pre style="background: #f5f5f5; padding: 15px; overflow: auto;">{error_details}</pre>
                </details>
                <p><a href="/manage/dashboard/" style="color: #4CAF50;">← Back to Dashboard</a></p>
            </body>
            </html>
        """, status=500)


def google_calendar_callback(request):
    """Handle OAuth callback from Google"""
    if 'admin_id' not in request.session:
        return redirect('login')
    
    # Get authorization code and state from URL
    code = request.GET.get('code')
    state = request.GET.get('state')
    
    # Verify state matches
    saved_state = request.session.get('google_oauth_state')
    print(f"DEBUG: Received State: {state}")
    print(f"DEBUG: Saved State: {saved_state}")
    
    if state != saved_state:
        return HttpResponse(f"State mismatch. Possible CSRF attack. <br>Received: {state}<br>Saved: {saved_state}<br><a href='/manage/google-calendar-authorize/'>Try Again</a>", status=400)
    
    try:
        meet_service = GoogleCalendarService()
        redirect_uri = request.build_absolute_uri('/manage/google-calendar-callback/')
        
        # Exchange code for credentials
        if meet_service.authenticate_from_code(code, redirect_uri):
            # Clean up session
            request.session.pop('google_oauth_state', None)
            
            return HttpResponse("""
                <html>
                <head>
                    <title>Authorization Successful</title>
                    <style>
                        body { font-family: Arial, sans-serif; text-align: center; padding: 50px; }
                        .success { color: #4CAF50; font-size: 24px; margin: 20px; }
                        .info { color: #666; margin: 20px; }
                        .button { 
                            background: #4CAF50; 
                            color: white; 
                            padding: 15px 30px; 
                            text-decoration: none; 
                            border-radius: 5px;
                            display: inline-block;
                            margin-top: 20px;
                        }
                    </style>
                </head>
                <body>
                    <div class="success">✅ Google Calendar Connected Successfully!</div>
                    <div class="info">You can now create meetings with Google Meet links.</div>
                    <a href="/manage/dashboard/" class="button">Go to Dashboard</a>
                </body>
                </html>
            """)
        else:
            return HttpResponse("Failed to authenticate with Google.", status=500)
            
    except Exception as e:
        return HttpResponse(f"Error during callback: {str(e)}", status=500)
