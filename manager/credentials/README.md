# Google Calendar API Setup Instructions - WEB APPLICATION

## 📋 How to Set Up Google Calendar API for Your Web App

### Step 1: Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable **Google Calendar API**:
   - Go to "APIs & Services" → "Library"
   - Search for "Google Calendar API"
   - Click "Enable"

### Step 2: Create OAuth 2.0 Credentials

1. Go to "APIs & Services" → "Credentials"
2. Click "Create Credentials" → "OAuth client ID"
3. **IMPORTANT: Select "Web application"** (NOT Desktop app)
4. Configure:
   - **Name**: AgroConnect Calendar Integration
   - **Authorized JavaScript origins**: 
     - `http://localhost:8000`
     - `http://127.0.0.1:8000`
     - (Add your production domain later)
   - **Authorized redirect URIs**: 
     - `http://localhost:8000/manage/google-calendar-callback/`
     - (Add production callback URL later)
5. Click "Create"
6. Download the credentials JSON file

### Step 3: Add Credentials to Your Project

1. Rename downloaded file to: `google_calendar_credentials.json`
2. Place it here: `c:\Users\raagh\OneDrive\Desktop\krishi (4)\agro\manager\credentials\`

### Step 4: First-Time Authorization (ONE-TIME SETUP)

1. **Login as admin**: `http://localhost:8000/manage/`
2. **Navigate to authorization URL**: `http://localhost:8000/manage/google-calendar-authorize/`
3. You'll be redirected to Google sign-in
4. **Sign in** with your Google account
5. **Grant permissions** to access your calendar
6. You'll be redirected back with success message
7. **Done!** A `token.json` file is automatically created

### Step 5: Create Meetings

Now you can schedule meetings with Google Meet links:
1. Go to equipment approval: `http://localhost:8000/manage/approve/`
2. Click "Schedule Meet" button
3. Fill in meeting details
4. **Real Google Meet link will be generated!** ✅

---

## 📁 File Structure
```
manager/
├── credentials/
│   ├── google_calendar_credentials.json  ← Your OAuth credentials (Web app type)
│   ├── token.json  ← Auto-generated after authorization
│   └── README.md
├── google_calendar.py  ← Web OAuth implementation
├── oauth_views.py  ← OAuth callback handlers
└── views.py
```

---

## 🚨 Troubleshooting

### "redirect_uri_mismatch" error
- Check that callback URL in Google Cloud Console **exactly matches**:
  - `http://localhost:8000/manage/google-calendar-callback/`
- No trailing differences, must be exact

### "access_denied" error
- Make sure you clicked "Allow" during Google authorization
- Re-authorize: Visit `/manage/google-calendar-authorize/` again

### "invalid_grant" error  
- Token expired - delete `token.json` and re-authorize
- Visit `/manage/google-calendar-authorize/` again

### Production Deployment
When deploying to production:
1. Add your production domain to authorized origins
2. Add production callback URL: `https://yourdomain.com/manage/google-calendar-callback/`
3. Re-authorize if needed

---

## ✅ Verification

Test that OAuth is working:
```python
# In Django shell:
from manager.google_calendar import GoogleCalendarService
service = GoogleCalendarService()
print(service.authenticate())  # Should print True
```

---

## 🔗 Quick Links
- [Google Cloud Console](https://console.cloud.google.com/)
- [Enable Calendar API](https://console.cloud.google.com/apis/library/calendar-json.googleapis.com)
- [OAuth Credentials](https://console.cloud.google.com/apis/credentials)
