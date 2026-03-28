from django.db import models
from django.utils import timezone
import os
from django.db.models import Max

def get_equipment_upload_path(instance, filename):
    # All equipment is for rent only
    return os.path.join('equipment', 'rent', filename)

def get_proof_upload_path(instance, filename):
    return os.path.join('equipment/proof_of_ownership', filename)

class Seller(models.Model):
    email = models.EmailField(unique=True)
    otp = models.CharField(max_length=6, blank=True, null=True)
    otp_created_at = models.DateTimeField(blank=True, null=True)
    username = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=15, blank=True)
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)
    location = models.CharField(max_length=255, blank=True)
    is_blocked = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.email

class Equipment(models.Model):
    equipment_code = models.CharField(max_length=10, unique=True, blank=True)
    seller = models.ForeignKey(Seller, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    brand = models.CharField(max_length=100)
    model = models.CharField(max_length=100)
    description = models.TextField()
    is_for_rent = models.BooleanField(default=True)
    rent_price_per_day = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    ownership_proof = models.FileField(upload_to=get_proof_upload_path, null=True, blank=True)
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    def save(self, *args, **kwargs):
        if not self.equipment_code:
            # Get max code from existing entries
            last_code = Equipment.objects.aggregate(Max('equipment_code'))['equipment_code__max']
            if last_code and last_code.startswith('EQ'):
                try:
                    last_number = int(last_code[2:])
                    next_number = last_number + 1
                except:
                    next_number = Equipment.objects.count() + 1
            else:
                next_number = 1
            self.equipment_code = f"EQ{next_number:04}"
        super().save(*args, **kwargs)

class EquipmentImage(models.Model):
    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to=get_equipment_upload_path)

# Food Products Models
def get_food_product_upload_path(instance, filename):
    return os.path.join('food_products', filename)

def get_certificate_upload_path(instance, filename):
    return os.path.join('food_products', 'certificates', filename)

class FoodProduct(models.Model):
    PRODUCT_CATEGORIES = [
        ('Rice', 'Rice'),
        ('Barley', 'Barley'),
        ('Wheat', 'Wheat'),
        ('Wheat Atta', 'Wheat Atta'),
    ]
    
    product_code = models.CharField(max_length=10, unique=True, blank=True)
    seller = models.ForeignKey(Seller, on_delete=models.CASCADE, related_name='food_products')
    product_name = models.CharField(max_length=100, choices=PRODUCT_CATEGORIES)
    quantity_kg = models.DecimalField(max_digits=10, decimal_places=2)
    price_per_kg = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True)
    
    # New Quality Check Fields
    shelf_life = models.IntegerField(null=True, blank=True, help_text="Shelf Life in Months")
    crop_grown_date = models.DateField(null=True, blank=True)
    used_by_date = models.DateField(null=True, blank=True)
    
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
    sold_quantity = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    
    def save(self, *args, **kwargs):
        if not self.product_code:
            # Get max code from existing entries
            last_code = FoodProduct.objects.aggregate(Max('product_code'))['product_code__max']
            if last_code and last_code.startswith('FP'):
                try:
                    last_number = int(last_code[2:])
                    next_number = last_number + 1
                except:
                    next_number = FoodProduct.objects.count() + 1
            else:
                next_number = 1
            self.product_code = f"FP{next_number:04}"
            
        if self.shelf_life and self.crop_grown_date:
            from dateutil.relativedelta import relativedelta
            from django.utils.dateparse import parse_date
            import datetime

            try:
                # Ensure correct types
                shelf_life_months = int(self.shelf_life)
                
                crop_date = self.crop_grown_date
                if isinstance(crop_date, str):
                    crop_date = parse_date(crop_date)
                
                if crop_date:
                    # STRICTLY Force the calculation
                    self.used_by_date = crop_date + relativedelta(months=shelf_life_months)

            except (ValueError, TypeError):
                # If parsing fails, we might want to log it, but for now just pass
                pass

        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.product_name} - {self.product_code}"

class FoodProductImage(models.Model):
    product = models.ForeignKey(FoodProduct, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to=get_food_product_upload_path)
    uploaded_at = models.DateTimeField(auto_now_add=True)

class FoodPayment(models.Model):
    from farmer.models import Buyer
    
    payment_id = models.CharField(max_length=100)
    order_id = models.CharField(max_length=100)
    buyer = models.ForeignKey(Buyer, on_delete=models.SET_NULL, null=True)
    food_product = models.ForeignKey(FoodProduct, on_delete=models.SET_NULL, null=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, default='Success')
    platform_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.payment_id} - {self.quantity}kg"

class SellerNotification(models.Model):
    seller = models.ForeignKey(Seller, on_delete=models.CASCADE, related_name='notifications')
    message = models.TextField()
    link = models.URLField(blank=True, null=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Notification for {self.seller.email}"
