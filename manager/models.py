from django.db import models
from django.utils import timezone

class Admin(models.Model):
    email = models.CharField(max_length=255)
    password = models.CharField(max_length=255)

    class Meta:
        db_table = 'admin'  # Tells Django to use this table name

    def __str__(self):
        return self.email

class AdminNotification(models.Model):
    message = models.TextField()
    link = models.URLField(blank=True, null=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Admin Notification: {self.message[:20]}..."


class Meeting(models.Model):
    """Model to store scheduled Google Meet meetings between admin and sellers"""
    MEETING_TYPE_CHOICES = [
        ('equipment', 'Equipment Approval'),
        ('food', 'Food Product Approval'),
    ]
    
    MODE_CHOICES = [
        ('online', 'Online (Google Meet)'),
        ('offline', 'Offline (In-Person)'),
    ]
    
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    # Meeting type and related objects
    meeting_type = models.CharField(max_length=20, choices=MEETING_TYPE_CHOICES)
    mode = models.CharField(max_length=10, choices=MODE_CHOICES, default='online')
    location = models.CharField(max_length=255, blank=True, null=True, help_text="Location for offline meetings")
    seller = models.ForeignKey('holder.Seller', on_delete=models.CASCADE, related_name='meetings')
    equipment = models.ForeignKey('holder.Equipment', null=True, blank=True, on_delete=models.SET_NULL)
    food_product = models.ForeignKey('holder.FoodProduct', null=True, blank=True, on_delete=models.SET_NULL)
    
    # Meeting details
    scheduled_time = models.DateTimeField()
    duration_minutes = models.IntegerField(default=30)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    
    # Google Meet details
    google_meet_link = models.URLField(max_length=500, blank=True)
    google_event_id = models.CharField(max_length=255, blank=True)
    
    # Status tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-scheduled_time']
        db_table = 'meetings'
    
    def __str__(self):
        return f"{self.get_meeting_type_display()} - {self.seller.username} - {self.scheduled_time.strftime('%Y-%m-%d %H:%M')}"
