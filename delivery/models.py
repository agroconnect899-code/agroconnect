from django.db import models
from django.utils import timezone
import os

def get_agent_proof_path(instance, filename):
    return os.path.join('delivery_agents', 'proofs', filename)

def get_agent_profile_path(instance, filename):
    return os.path.join('delivery_agents', 'profiles', filename)

class DeliveryAgent(models.Model):
    # Admin provided fields
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=255)  # Store plain or hashed? Django AbstractBaseUser is better but for now simple model as per pattern
    
    # Agent filled fields
    phone = models.CharField(max_length=15, blank=True, null=True)
    vehicle_number = models.CharField(max_length=20, blank=True, null=True)
    location = models.CharField(max_length=255, blank=True, null=True)
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)
    
    profile_image = models.ImageField(upload_to=get_agent_profile_path, blank=True, null=True)
    proof_document = models.FileField(upload_to=get_agent_proof_path, blank=True, null=True)
    
    is_profile_complete = models.BooleanField(default=False)
    is_password_changed = models.BooleanField(default=False)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.name

class DeliveryTask(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('assigned', 'Assigned'),
        ('picked_up', 'Picked Up'),
        ('out_for_delivery', 'Out for Delivery'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    )

    agent = models.ForeignKey(DeliveryAgent, on_delete=models.SET_NULL, null=True, blank=True, related_name='tasks')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Linked Orders
    equipment_request = models.ForeignKey('farmer.EquipmentRequest', on_delete=models.CASCADE, null=True, blank=True, related_name='delivery_tasks')
    food_payment = models.ForeignKey('holder.FoodPayment', on_delete=models.CASCADE, null=True, blank=True, related_name='delivery_tasks')
    
    # Address Snapshots
    pickup_address = models.TextField()
    delivery_address = models.TextField()
    
    # Verification
    delivery_otp = models.CharField(max_length=6, blank=True, null=True)
    
    # Timestamps
    scheduled_date = models.DateTimeField(blank=True, null=True, help_text="Planned delivery date (usually start date of rental)")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    delivered_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f"Task #{self.id} - {self.status}"
