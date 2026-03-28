from django import forms
from .models import DeliveryAgent

class DeliveryAgentCreationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)
    
    class Meta:
        model = DeliveryAgent
        fields = ['name', 'email', 'password']

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email and not email.lower().endswith('@gmail.com'):
            raise forms.ValidationError('Email must end with @gmail.com')
        return email

class DeliveryAgentProfileForm(forms.ModelForm):
    class Meta:
        model = DeliveryAgent
        fields = ['phone', 'vehicle_number', 'location', 'profile_image', 'proof_document']

    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if phone:
            phone = ''.join(filter(str.isdigit, phone))
            if len(phone) != 10:
                raise forms.ValidationError('Phone number must be exactly 10 digits.')
        return phone

    def clean_vehicle_number(self):
        vehicle_number = self.cleaned_data.get('vehicle_number')
        if vehicle_number:
            vehicle_number = vehicle_number.strip().upper().replace('-', '').replace(' ', '')
            import re
            # Format: KA20EX6645 or KA20E6645 (2 letters, 2 digits, 1-2 letters, 4 digits)
            pattern = r'^[A-Z]{2}[0-9]{2}[A-Z]{1,2}[0-9]{4}$'
            if not re.match(pattern, vehicle_number):
                raise forms.ValidationError('Vehicle number must be in format KA20E6645 or KA20EX6645')
        return vehicle_number
