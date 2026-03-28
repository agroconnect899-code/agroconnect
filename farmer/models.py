from django.db import models
from holder.models import Equipment
from django.utils import timezone
from django.core.validators import RegexValidator
import os

def document_image_upload_path(instance, filename):
    """Generate upload path for Identity documents"""
    # Get file extension
    ext = filename.split('.')[-1].lower()
    # Create filename using email and timestamp
    import time
    timestamp = str(int(time.time()))
    filename = f"{instance.email.split('@')[0]}_{timestamp}.{ext}"
    return os.path.join('Documents', filename)

# Alias for backward compatibility with migrations
aadhaar_image_upload_path = document_image_upload_path

class Buyer(models.Model):
    email = models.EmailField(unique=True)
    otp = models.CharField(max_length=10, blank=True, null=True)
    otp_created_at = models.DateTimeField(auto_now_add=True)
    
    name = models.CharField(max_length=100, blank=True, null=True)
    profile_image = models.URLField(blank=True, null=True)
    phone = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    
    # Document fields
    DOCUMENT_TYPE_CHOICES = (
        ('aadhaar', 'Aadhaar Card'),
        ('passport', 'Passport'),
        ('voter_id', 'Voter ID'),
        ('driving_licence', 'Driving Licence'),
    )
    
    document_type = models.CharField(
        max_length=20, 
        choices=DOCUMENT_TYPE_CHOICES, 
        blank=True, 
        null=True,
        default='aadhaar'
    )
    
    document_number = models.CharField(
        max_length=50, 
        blank=True, 
        null=True,
        help_text="Identity document number"
    )
    
    document_image = models.ImageField(
        upload_to=document_image_upload_path, 
        blank=True,
        null=True,
        help_text="Upload identity document image (JPG, PNG, PDF supported)"
    )
    document_uploaded_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return self.email

    def save(self, *args, **kwargs):
        # Update document_uploaded_at when image is uploaded
        if self.document_image and not self.document_uploaded_at:
            from django.utils import timezone
            self.document_uploaded_at = timezone.now()
        super().save(*args, **kwargs)

    

class EquipmentRequest(models.Model):
    REQUEST_TYPE_CHOICES = (
        ('rent', 'Rent'),
    )

    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('returned', 'Returned'),
    )

    buyer = models.ForeignKey(Buyer, on_delete=models.CASCADE)
    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE)
    request_type = models.CharField(max_length=10, choices=REQUEST_TYPE_CHOICES, default='rent')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    from_date = models.DateField()
    to_date = models.DateField()
    deposit_paid = models.BooleanField(default=False)  # Only for rental
    timestamp = models.DateTimeField(default=timezone.now)
    # Return tracking
    is_returned = models.BooleanField(default=False)
    returned_at = models.DateField(blank=True, null=True)
    fine_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    refund_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.buyer.name} - {self.equipment.name} (Rent) - {self.status}"
    

    

class BuyerNotification(models.Model):
    buyer = models.ForeignKey('Buyer', on_delete=models.CASCADE)
    equipment_request = models.ForeignKey('EquipmentRequest', on_delete=models.CASCADE)  # Only rental requests
    message = models.TextField()
    link = models.URLField(blank=True, null=True)
    is_read = models.BooleanField(default=False)
    is_popup_shown = models.BooleanField(default=False)  # Add this field to prevent duplicate popups
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Notification for {self.buyer.name} - {self.equipment_request.equipment.name}"
    
class Payment(models.Model):
    equipment_request = models.OneToOneField(EquipmentRequest, on_delete=models.CASCADE)
    razorpay_order_id = models.CharField(max_length=255, unique=True)
    razorpay_payment_id = models.CharField(max_length=255, blank=True, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=50, default="created")  # created, paid, failed
    platform_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Payment for Request #{self.equipment_request.id} - {self.status}"
