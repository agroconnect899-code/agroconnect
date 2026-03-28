
import os

content = """<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AgroConnect Profile</title>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: #f8faf7;
            background-image:
                radial-gradient(circle at 25% 25%, rgba(255, 152, 0, 0.05) 0%, transparent 50%),
                radial-gradient(circle at 75% 75%, rgba(255, 152, 0, 0.05) 0%, transparent 50%),
                linear-gradient(135deg, rgba(255, 152, 0, 0.02) 0%, rgba(255, 193, 7, 0.02) 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
            position: relative;
        }

        body::before {
            content: '';
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background-image:
                url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%23FF9800' fill-opacity='0.02'%3E%3Cpath d='M30 30c0-11.046-8.954-20-20-20s-20 8.954-20 20 8.954 20 20 20 20-8.954 20-20zm0 0c0 11.046 8.954 20 20 20s20-8.954 20-20-8.954-20-20-20-20 8.954-20 20z'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E");
            pointer-events: none;
            z-index: -1;
        }

        .profile-container {
            background: rgba(255, 255, 255, 0.98);
            backdrop-filter: blur(10px);
            border-radius: 20px;
            padding: 50px 40px;
            box-shadow: 0 8px 32px rgba(255, 152, 0, 0.08);
            border: 1px solid rgba(255, 152, 0, 0.1);
            width: 100%;
            max-width: 700px;
            animation: slideIn 0.8s ease-out;
            position: relative;
            overflow: hidden;
        }

        .profile-container::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 4px;
            background: linear-gradient(90deg, #FF9800, #FF9800, #FFC107);
            animation: shimmer 2s infinite;
        }

        @keyframes slideIn {
            from {
                opacity: 0;
                transform: translateY(30px);
            }

            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        @keyframes shimmer {
            0% {
                transform: translateX(-100%);
            }

            100% {
                transform: translateX(100%);
            }
        }

        .profile-header-section {
            text-align: center;
            margin-bottom: 40px;
            padding-bottom: 20px;
            border-bottom: 1px solid rgba(255, 152, 0, 0.1);
        }

        .profile-header {
            margin-bottom: 25px;
        }

        .profile-header img {
            width: 80px;
            height: 80px;
            border-radius: 50%;
            object-fit: cover;
            border: 3px solid #FF9800;
            box-shadow: 0 0 0 5px rgba(255, 152, 0, 0.1);
            margin: 0 auto 15px;
            display: block;
        }

        .initial-circle {
            width: 80px;
            height: 80px;
            border-radius: 50%;
            margin: 0 auto 15px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 32px;
            font-weight: bold;
            color: white;
            background-color: #FF9800;
            border: 3px solid #FF9800;
            box-shadow: 0 0 0 5px rgba(255, 152, 0, 0.1);
        }

        .profile-header strong {
            display: block;
            font-size: 1.2rem;
            color: #333;
            margin-top: 5px;
        }

        h2 {
            color: #FF9800;
            font-size: 2rem;
            font-weight: 600;
            margin-bottom: 15px;
        }

        .subtitle {
            color: #666;
            font-size: 1rem;
            line-height: 1.4;
        }

        .form-container {
            animation: fadeInUp 0.8s ease-out 0.5s both;
        }

        .form-group {
            position: relative;
            margin-bottom: 20px;
        }

        /* Form sections */
        .form-section {
            margin-bottom: 30px;
            padding: 20px;
            background: rgba(255, 152, 0, 0.02);
            border-radius: 15px;
            border: 1px solid rgba(255, 152, 0, 0.1);
        }

        .form-section h3 {
            color: #FF9800;
            font-size: 1.3rem;
            margin-bottom: 20px;
            display: flex;
            align-items: center;
            gap: 10px;
        }

        label {
            display: block;
            color: #FF9800;
            font-weight: 600;
            margin-bottom: 8px;
            font-size: 1rem;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        label i {
            font-size: 1.1rem;
        }

        input[type="text"],
        input[type="file"],
        textarea,
        select {
            width: 100%;
            padding: 12px 15px;
            border: 2px solid rgba(255, 152, 0, 0.2);
            border-radius: 10px;
            font-size: 16px;
            transition: all 0.3s ease;
            background: rgba(255, 255, 255, 0.8);
            color: #333;
        }

        input[type="text"]:focus,
        input[type="file"]:focus,
        textarea:focus,
        select:focus {
            outline: none;
            border-color: #FF9800;
            box-shadow: 0 0 0 3px rgba(255, 152, 0, 0.1);
            transform: translateY(-2px);
            background: rgba(255, 255, 255, 1);
        }

        input[type="text"]::placeholder,
        textarea::placeholder {
            color: #bbb;
        }

        input[readonly] {
            background: rgba(255, 152, 0, 0.05);
            color: #666;
            cursor: not-allowed;
        }

        textarea {
            resize: vertical;
            min-height: 100px;
        }

        select {
            appearance: none;
            padding-right: 35px !important;
            cursor: pointer;
        }

        /* File input styling */
        input[type="file"] {
            padding: 8px 12px;
            cursor: pointer;
        }

        /* Aadhaar image preview */
        .image-preview {
            margin-top: 15px;
            text-align: center;
        }

        .image-preview img {
            max-width: 200px;
            max-height: 150px;
            border-radius: 10px;
            border: 2px solid rgba(255, 152, 0, 0.3);
            box-shadow: 0 4px 15px rgba(255, 152, 0, 0.1);
        }

        .image-preview .no-image {
            padding: 30px;
            background: rgba(255, 152, 0, 0.05);
            border: 2px dashed rgba(255, 152, 0, 0.3);
            border-radius: 10px;
            color: #999;
        }

        /* Verification status */
        .verification-status {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.85rem;
            font-weight: 600;
            margin-left: 10px;
        }

        .verification-status.verified {
            background: rgba(76, 175, 80, 0.1);
            color: #4CAF50;
            border: 1px solid rgba(76, 175, 80, 0.3);
        }

        .verification-status.pending {
            background: rgba(255, 193, 7, 0.1);
            color: #FFC107;
            border: 1px solid rgba(255, 193, 7, 0.3);
        }

        .verification-status.not-uploaded {
            background: rgba(158, 158, 158, 0.1);
            color: #9E9E9E;
            border: 1px solid rgba(158, 158, 158, 0.3);
        }

        /* Button container for inline layout */
        .button-container {
            display: flex;
            gap: 15px;
            margin-bottom: 20px;
        }

        .submit-btn,
        .location-btn {
            flex: 1;
            padding: 15px;
            background: linear-gradient(135deg, #FF9800 0%, #F57C00 100%);
            color: white;
            border: none;
            border-radius: 15px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
            position: relative;
            overflow: hidden;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 10px;
        }

        .submit-btn::before,
        .location-btn::before {
            content: '';
            position: absolute;
            top: 0;
            left: -100%;
            width: 100%;
            height: 100%;
            background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.2), transparent);
            transition: left 0.5s ease;
        }

        .submit-btn:hover,
        .location-btn:hover {
            transform: translateY(-3px);
            box-shadow: 0 10px 25px rgba(255, 152, 0, 0.3);
        }

        .submit-btn:hover::before,
        .location-btn:hover::before {
            left: 100%;
        }

        .submit-btn:active,
        .location-btn:active {
            transform: translateY(-1px);
        }

        .submit-btn:disabled,
        .location-btn:disabled {
            opacity: 0.7;
            cursor: not-allowed;
            transform: none;
        }

        /* Validation message styles */
        .validation-message {
            font-size: 0.85rem;
            margin-top: 5px;
            padding: 5px 10px;
            border-radius: 5px;
            display: none;
            animation: fadeIn 0.3s ease-out;
        }

        .validation-message.error {
            color: #d32f2f;
            background: rgba(211, 47, 47, 0.1);
            border: 1px solid rgba(211, 47, 47, 0.2);
            display: block;
        }

        .validation-message.success {
            color: #388e3c;
            background: rgba(56, 142, 60, 0.1);
            border: 1px solid rgba(56, 142, 60, 0.2);
            display: block;
        }

        /* Input validation states */
        input.invalid {
            border-color: #d32f2f !important;
            box-shadow: 0 0 0 3px rgba(211, 47, 47, 0.1) !important;
        }

        input.valid {
            border-color: #388e3c !important;
            box-shadow: 0 0 0 3px rgba(56, 142, 60, 0.1) !important;
        }

        /* File upload info */
        .file-info {
            font-size: 0.85rem;
            color: #666;
            margin-top: 5px;
            font-style: italic;
        }

        @keyframes fadeIn {
            from {
                opacity: 0;
                transform: translateY(-10px);
            }

            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        .btn-icon {
            font-size: 1.1rem;
        }

        .loading-spinner {
            display: inline-block;
            width: 20px;
            height: 20px;
            border: 2px solid rgba(255, 255, 255, 0.3);
            border-radius: 50%;
            border-top-color: white;
            animation: spin 1s ease-in-out infinite;
        }

        @keyframes spin {
            to {
                transform: rotate(360deg);
            }
        }

        .help-links {
            display: flex;
            justify-content: center;
            gap: 20px;
            flex-wrap: wrap;
            margin-top: 30px;
            animation: fadeInUp 0.8s ease-out 1.1s both;
        }

        .help-link {
            color: #FF9800;
            text-decoration: none;
            font-weight: 500;
            padding: 8px 12px;
            border-radius: 8px;
            transition: all 0.3s ease;
            display: flex;
            align-items: center;
            gap: 6px;
            font-size: 0.9rem;
        }

        .help-link:hover {
            background: rgba(255, 152, 0, 0.1);
            transform: translateY(-2px);
            text-decoration: none;
            color: #E65100;
        }

        .floating-elements {
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            pointer-events: none;
            overflow: hidden;
        }



        .floating-icon {
            position: absolute;
            color: rgba(255, 152, 0, 0.1);
            font-size: 3rem;
            animation: float 6s ease-in-out infinite;
        }

        .floating-icon:nth-child(1) {
            top: 10%;
            left: 10%;
            animation-delay: 0s;
        }

        .floating-icon:nth-child(2) {
            top: 20%;
            right: 15%;
            animation-delay: 2s;
        }

        .floating-icon:nth-child(3) {
            bottom: 15%;
            left: 20%;
            animation-delay: 4s;
        }

        @keyframes float {

            0%,
            100% {
                transform: translateY(0px) rotate(0deg);
            }

            50% {
                transform: translateY(-20px) rotate(5deg);
            }
        }

        @keyframes fadeInDown {
            from {
                opacity: 0;
                transform: translateY(-20px);
            }

            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        @keyframes fadeInUp {
            from {
                opacity: 0;
                transform: translateY(20px);
            }

            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        /* Django messages styling */
        .messages {
            margin-bottom: 20px;
        }

        .profile-status-box {
            margin-bottom: 20px;
            padding: 15px;
            border-radius: 10px;
        }

        .profile-status-box.complete {
            background: #d4edda;
            border: 1px solid #c3e6cb;
            color: #155724;
        }

        .profile-status-box.incomplete {
            background: #f8d7da;
            border: 1px solid #f5c6cb;
            color: #721c24;
        }

        .alert {
            padding: 12px 16px;
            border-radius: 8px;
            margin-bottom: 10px;
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .alert-success {
            background-color: rgba(76, 175, 80, 0.1);
            border: 1px solid rgba(76, 175, 80, 0.3);
            color: #4CAF50;
        }

        .alert-error {
            background-color: rgba(244, 67, 54, 0.1);
            border: 1px solid rgba(244, 67, 54, 0.3);
            color: #f44336;
        }

        /* Responsive Design */
        @media (max-width: 650px) {
            .profile-container {
                padding: 40px 25px;
                margin: 10px;
            }

            .profile-header-section {
                margin-bottom: 35px;
            }

            .profile-header {
                margin-bottom: 20px;
            }

            h2 {
                font-size: 1.7rem;
                margin-bottom: 12px;
            }

            .profile-image-circle {
                width: 70px;
                height: 70px;
            }

            input[type="text"],
            input[type="file"],
            textarea {
                padding: 10px 12px;
                font-size: 15px;
            }

            .button-container {
                flex-direction: column;
                gap: 10px;
            }

            .submit-btn,
            .location-btn {
                padding: 14px;
                font-size: 15px;
            }

            .help-links {
                flex-direction: column;
                align-items: center;
                gap: 10px;
            }

            .help-link {
                width: 100%;
                max-width: 200px;
                justify-content: center;
            }

            .form-section {
                padding: 15px;
            }

            .form-section h3 {
                font-size: 1.1rem;
            }
        }

        @media (max-width: 400px) {
            .profile-container {
                padding: 30px 20px;
            }
        }
    </style>
</head>

<body>
    <div class="floating-elements">
        <i class="fas fa-id-card floating-icon"></i>
        <i class="fas fa-phone floating-icon"></i>
        <i class="fas fa-user floating-icon"></i>
    </div>

    <div class="profile-container">
        <div class="profile-header-section">
            <div class="profile-header">
                {% if profile_image %}
                <img src="{{ profile_image }}" alt="Profile Image" class="profile-image-circle">
                {% else %}
                <div class="initial-circle">
                    {{ name|default:email|slice:":1"|upper }}
                </div>
                {% endif %}
                <strong>{{ name|default:email }}</strong>
            </div>
            <h2>My Profile</h2>
            <p class="subtitle">Update your personal information and verify your identity</p>
        </div>

        <!-- Display Django messages -->
        {% if messages %}
        <div class="messages">
            {% for message in messages %}
            <div class="alert alert-{{ message.tags }}">
                {% if message.tags == 'success' %}
                <i class="fas fa-check-circle"></i>
                {% elif message.tags == 'error' %}
                <i class="fas fa-exclamation-circle"></i>
                {% endif %}
                {{ message }}
            </div>
            {% endfor %}
        </div>
        {% endif %}

        <!-- Profile Validation Debug Info -->
        {% if profile_complete is not None %}
        <div class="profile-status-box {% if profile_complete %}complete{% else %}incomplete{% endif %}">
            <strong>Profile Status:</strong>
            {% if profile_complete %}
            ✅ Complete - You can rent equipment
            {% else %}
            ❌ Incomplete - Missing: {{ missing_fields|join:", " }}
            {% endif %}
        </div>
        {% endif %}

        <form method="POST" action="{% url 'update_address' %}" enctype="multipart/form-data" id="profileForm">
            {% csrf_token %}

            <!-- Basic Information Section -->
            <div class="form-section">
                <h3><i class="fas fa-user-circle"></i> Basic Information</h3>

                <div class="form-group">
                    <label for="email"><i class="fas fa-envelope"></i> Email:</label>
                    <input type="text" value="{{ email }}" readonly class="profile-input">
                </div>

                <div class="form-group">
                    <label for="name"><i class="fas fa-user"></i> Full Name:</label>
                    <input type="text" name="name" id="name" placeholder="Enter your full name" value="{{ name }}"
                        class="profile-input" required>
                    <div class="validation-message" id="nameError"></div>
                </div>

                <div class="form-group">
                    <label for="phone"><i class="fas fa-phone"></i> Phone Number:</label>
                    <input type="text" name="phone" id="phone" placeholder="Enter 10-digit phone number"
                        value="{{ phone }}" class="profile-input" maxlength="10">
                    <div class="validation-message" id="phoneError"></div>
                </div>

                <div class="form-group">
                    <label for="address"><i class="fas fa-map-marker-alt"></i> Address:</label>
                    <textarea name="address" id="address" rows="3"
                        placeholder="Street, Area, Taluk, District, State, Country - Pincode"
                        class="profile-textarea">{{ address }}</textarea>
                </div>

                <!-- Hidden fields for latitude and longitude -->
                <input type="hidden" name="latitude" id="latitude" value="{{ latitude|default:'' }}">
                <input type="hidden" name="longitude" id="longitude" value="{{ longitude|default:'' }}">
            </div>

            <!-- Identity Verification Section -->
            <div class="form-section">
                <h3><i class="fas fa-id-card"></i> Identity Verification</h3>

                <div class="form-group">
                    <label for="document_type"><i class="fas fa-list"></i> Document Type:</label>
                    <div style="position: relative;">
                        <select name="document_type" id="document_type" class="profile-input">
                            <option value="aadhaar" {% if document_type == 'aadhaar' %}selected{% endif %}>Aadhaar Card
                            </option>
                            <option value="passport" {% if document_type == 'passport' %}selected{% endif %}>Passport
                            </option>
                            <option value="voter_id" {% if document_type == 'voter_id' %}selected{% endif %}>Voter ID
                            </option>
                            <option value="driving_licence" {% if document_type == 'driving_licence' %}selected{% endif %}>Driving Licence
                            </option>
                        </select>
                        <i class="fas fa-chevron-down"
                            style="position: absolute; right: 15px; top: 50%; transform: translateY(-50%); pointer-events: none; color: #666;"></i>
                    </div>
                </div>

                <div class="form-group">
                    <label for="document_number"><i class="fas fa-id-card"></i> Document Number:</label>
                    <input type="text" name="document_number" id="document_number"
                        placeholder="Enter 12-digit Aadhaar number" value="{{ document_number|default:'' }}"
                        class="profile-input">
                    <div class="validation-message" id="documentError"></div>
                </div>

                <div class="form-group">
                    <label for="document_image"><i class="fas fa-upload"></i> Document Image:</label>
                    <input type="file" name="document_image" id="document_image" accept=".jpg,.jpeg,.png,.pdf"
                        class="profile-input">
                    <div class="file-info">Supported formats: JPG, PNG, PDF (Max size: 5MB)</div>
                    <div class="validation-message" id="documentImageError"></div>

                    <!-- Image Preview -->
                    <div class="image-preview">
                        {% if document_image %}
                        <img src="{{ document_image.url }}" alt="Document" id="imagePreview">
                        {% else %}
                        <div class="no-image" id="noImagePlaceholder">
                            <i class="fas fa-id-card" style="font-size: 2rem; color: #ccc;"></i>
                            <p>No document image uploaded</p>
                        </div>
                        {% endif %}
                    </div>
                </div>
            </div>

            <!-- Button container for inline layout -->
            <div class="button-container">
                <button type="button" onclick="getLocation()" class="location-btn" id="locationBtn">
                    <i class="fas fa-map-marker-alt btn-icon" id="locationIcon"></i>
                    <span id="locationText">Get Current Location</span>
                </button>
                <button type="submit" class="submit-btn" id="saveBtn">
                    <i class="fas fa-save btn-icon" id="saveIcon"></i>
                    <span id="saveText">Save Profile</span>
                </button>
            </div>
        </form>

        <div class="help-links">
            <a href="{% url 'dashboard' %}" class="help-link">
                <i class="fas fa-arrow-left"></i>
                Back to Dashboard
            </a>
        </div>
    </div>

    <script>
        function getLocation() {
            const btn = document.getElementById("locationBtn");
            const btnText = document.getElementById("locationText");
            const btnIcon = document.getElementById("locationIcon");

            if (!navigator.geolocation) {
                alert("Geolocation not supported by your browser.");
                return;
            }

            // Add loading state
            btn.disabled = true;
            btnIcon.className = 'loading-spinner';
            btnText.textContent = 'Getting Location...';

            navigator.geolocation.getCurrentPosition(success, error, {
                enableHighAccuracy: true,
                timeout: 10000,
                maximumAge: 0
            });
        }

        function resetLocationButton() {
            const btn = document.getElementById("locationBtn");
            const btnText = document.getElementById("locationText");
            const btnIcon = document.getElementById("locationIcon");

            btn.disabled = false;
            btnIcon.className = 'fas fa-map-marker-alt btn-icon';
            btnText.textContent = 'Get Current Location';
        }

        function success(position) {
            const latitude = position.coords.latitude;
            const longitude = position.coords.longitude;

            console.log(`Latitude: ${latitude}, Longitude: ${longitude}`);

            // Update hidden inputs
            document.getElementById('latitude').value = latitude;
            document.getElementById('longitude').value = longitude;

            // Fetch address from Nominatim API
            fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${latitude}&lon=${longitude}`)
                .then(response => response.json())
                .then(data => {
                    document.getElementById('address').value = data.display_name;
                    resetLocationButton();
                })
                .catch(error => {
                    console.error('Error fetching address:', error);
                    alert("Could not fetch address details.");
                    resetLocationButton();
                });
        }

        function error(err) {
            console.warn(`ERROR(${err.code}): ${err.message}`);
            resetLocationButton();
            if (err.code === 1) {
                alert("Permission denied. Please allow location access.");
            } else if (err.code === 2) {
                alert("Location unavailable. Try again later.");
            } else if (err.code === 3) {
                alert("Location request timed out.");
            } else {
                alert("An unknown error occurred.");
            }
        }

        // --- Client-Side Validation & Image Preview ---
        document.addEventListener('DOMContentLoaded', function () {
            const form = document.getElementById('profileForm');
            const saveBtn = document.getElementById('saveBtn');

            const allowedExtensions = ['jpg', 'jpeg', 'png', 'pdf'];
            const maxFileSize = 5 * 1024 * 1024; // 5MB

            // Image Preview Logic
            document.getElementById('document_image').addEventListener('change', function (e) {
                const file = e.target.files[0];
                const preview = document.getElementById('imagePreview');
                const placeholder = document.getElementById('noImagePlaceholder');
                const errorDiv = document.getElementById('documentImageError');

                if (file) {
                    const extension = file.name.split('.').pop().toLowerCase();

                    if (!allowedExtensions.includes(extension)) {
                        errorDiv.textContent = 'Invalid file type. Only JPG, PNG, PDF allowed.';
                        errorDiv.className = 'validation-message error';
                        this.value = ''; // Clear input
                        return;
                    }

                    if (file.size > maxFileSize) {
                        errorDiv.textContent = 'File too large. Max size is 5MB.';
                        errorDiv.className = 'validation-message error';
                        this.value = '';
                        return;
                    }

                    errorDiv.textContent = ''; // Clear error

                    if (extension !== 'pdf') {
                        const reader = new FileReader();
                        reader.onload = function (e) {
                            if (preview) {
                                preview.src = e.target.result;
                                preview.style.display = 'block';
                            } else {
                                // Create image if not exists
                                const img = document.createElement('img');
                                img.src = e.target.result;
                                img.id = 'imagePreview';
                                document.querySelector('.image-preview').appendChild(img);
                            }
                            if (placeholder) placeholder.style.display = 'none';
                        }
                        reader.readAsDataURL(file);
                    } else {
                        // For PDF, show generic icon or logic
                        if (placeholder) {
                            placeholder.innerHTML = '<i class="fas fa-file-pdf" style="font-size: 2rem; color: #F44336;"></i><p>' + file.name + '</p>';
                            placeholder.style.display = 'block';
                        }
                        if (preview) preview.style.display = 'none';
                    }
                }
            });

            // Form Validation on Submit
            form.addEventListener('submit', function (e) {
                let isValid = true;
                const name = document.getElementById('name');
                const phone = document.getElementById('phone');

                // Name validation
                if (name.value.trim().length < 3) {
                    showError('nameError', 'Name must be at least 3 characters.');
                    isValid = false;
                } else {
                    clearError('nameError');
                }

                // Phone validation
                if (phone.value.length > 0 && !/^\d{10}$/.test(phone.value)) {
                    showError('phoneError', 'Phone must be exactly 10 digits.');
                    isValid = false;
                } else {
                    clearError('phoneError');
                }

                if (!isValid) {
                    e.preventDefault();
                    // Shake button to indicate error
                    saveBtn.classList.add('shake');
                    setTimeout(() => saveBtn.classList.remove('shake'), 500);
                }
            });

            function showError(id, message) {
                const el = document.getElementById(id);
                el.textContent = message;
                el.className = 'validation-message error';
            }

            function clearError(id) {
                const el = document.getElementById(id);
                el.textContent = '';
                el.className = 'validation-message';
            }
        });

        // Add ripple effect to buttons
        document.querySelectorAll('.submit-btn, .location-btn').forEach(btn => {
            btn.addEventListener('click', function (e) {
                let x = e.clientX - e.target.offsetLeft;
                let y = e.clientY - e.target.offsetTop;
                let ripples = document.createElement('span');
                ripples.style.left = x + 'px';
                ripples.style.top = y + 'px';
                this.appendChild(ripples);
                setTimeout(() => {
                    ripples.remove()
                }, 1000);
            })
        });
    </script>
</body>

</html>"""

with open('c:/Users/raagh/OneDrive/Desktop/krishi (4)/agro/templates/farmer/profile.html', 'w', encoding='utf-8') as f:
    f.write(content)
print("Successfully wrote profile.html")
