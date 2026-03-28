
import os
import django
from datetime import date
from dateutil.relativedelta import relativedelta

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'agroconnect.settings')
django.setup()

from holder.models import FoodProduct, Seller

def verify_expiry_logic():
    print("Verifying Expiry Date Logic...")
    
    # 1. Create a dummy seller
    seller, _ = Seller.objects.get_or_create(email="test_expiry@example.com", defaults={'username': 'TestExpiry'})
    
    # 2. Test Case 1: Create Product with Shelf Life and Crop Date
    print("\nTest Case 1: Create Product")
    p1 = FoodProduct.objects.create(
        seller=seller,
        product_name="Rice",
        quantity_kg=10,
        price_per_kg=50,
        shelf_life=6, # 6 months
        crop_grown_date=date(2025, 1, 1),
        used_by_date=date(2025, 1, 2) # Intentionally wrong date, should be ignored
    )
    
    expected_expiry = date(2025, 1, 1) + relativedelta(months=6) # 2025-07-01
    print(f"  Shelf Life: {p1.shelf_life} months")
    print(f"  Crop Date: {p1.crop_grown_date}")
    print(f"  Input Expiry (Ignored): {date(2025, 1, 2)}")
    print(f"  Actual Expiry: {p1.used_by_date}")
    
    if p1.used_by_date == expected_expiry:
        print("  ✅ SUCCESS: Expiry date auto-generated correctly.")
    else:
        print(f"  ❌ FAILURE: Expected {expected_expiry}, got {p1.used_by_date}")
        
    # 3. Test Case 2: Update Shelf Life
    print("\nTest Case 2: Update Shelf Life")
    p1.shelf_life = 12
    p1.save()
    
    expected_expiry_2 = date(2025, 1, 1) + relativedelta(months=12) # 2026-01-01
    print(f"  New Shelf Life: {p1.shelf_life} months")
    print(f"  New Actual Expiry: {p1.used_by_date}")
    
    if p1.used_by_date == expected_expiry_2:
        print("  ✅ SUCCESS: Expiry date updated correctly.")
    else:
        print(f"  ❌ FAILURE: Expected {expected_expiry_2}, got {p1.used_by_date}")

    # Cleanup
    p1.delete()
    # seller.delete() # Keep seller for potential re-runs or other tests

if __name__ == "__main__":
    verify_expiry_logic()
