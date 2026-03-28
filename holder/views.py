from django.shortcuts import render,redirect,get_object_or_404
from .models import Seller,Equipment,EquipmentImage,FoodProduct,FoodProductImage,SellerNotification,FoodPayment
from manager.models import AdminNotification
from farmer.models import BuyerNotification, EquipmentRequest
from django.contrib import messages
from django.contrib.auth import logout as auth_logout
from django.core.mail import send_mail
import random
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils import timezone
from datetime import timedelta
import os
from django.conf import settings
import datetime
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.csrf import csrf_exempt
from .chatbot import process_chatbot_message
from django.core.files.storage import FileSystemStorage
from decimal import Decimal
from django.apps import apps
from django.db.models import Exists, OuterRef, F, Sum

# Fallback: ensure EquipmentRequest is available (handles rare import timing issues)
try:
    EquipmentRequest
except NameError:  # pragma: no cover
    EquipmentRequest = apps.get_model('farmer', 'EquipmentRequest')

def index(request):
    return render(request, 'index.html')


def email_login(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        otp = str(random.randint(100000, 999999))

        seller, created = Seller.objects.get_or_create(email=email)

        if seller.is_blocked:
            # Store email in session for use on blocked page if needed
            request.session['blocked_email'] = email
            return redirect('blocked_page')

        seller.otp = otp
        seller.otp_created_at = timezone.now()
        seller.save()

        context = {
            'otp': otp,
            'seller': seller,
            'expiry_time': '5'
        }
        html_content = render_to_string('seller/otp_email.html', context)

        # email_message = EmailMultiAlternatives(
        #     subject='Your OTP for Login',
        #     body='Please view this email in HTML format to see your OTP.',
        #     from_email='krishirent80@gmail.com',
        #     to=[email],
        # )
        # email_message.attach_alternative(html_content, "text/html")
        # email_message.send()

        request.session['email'] = email
        return render(request, 'seller/login.html', {
            'generated_otp': otp,
            'email': email
        })

    return render(request, 'seller/login.html')

def verify_otp(request):
    email = request.session.get('email')
    if not email:
        return redirect('email_login')

    if request.method == 'POST':
        otp_entered = request.POST.get('otp')
        try:
            seller = Seller.objects.get(email=email, otp=otp_entered)

            # Check if OTP is within 5 minutes
            if timezone.now() - seller.otp_created_at > timedelta(minutes=5):
                messages.error(request, "OTP has expired. Please request a new one.")
                return redirect('verify_otp')  # Optionally, you can resend OTP here

            request.session['seller_id'] = seller.id
            return redirect('home')

        except Seller.DoesNotExist:
            messages.error(request, "Invalid OTP. Please try again.")
            return redirect('verify_otp')

    return render(request, 'seller/verify_otp.html')

def resend_otp(request):
    email = request.session.get('email')
    if not email:
        return redirect('email_login')

    otp = str(random.randint(100000, 999999))
    try:
        seller = Seller.objects.get(email=email)
        seller.otp = otp
        seller.otp_created_at = timezone.now()
        seller.save()

        # Render the same HTML email template
        context = {
            'otp': otp,
            'seller': seller,
            'expiry_time': '5'
        }
        html_content = render_to_string('seller/otp_email.html', context)

        # Send the HTML email
        # email_message = EmailMultiAlternatives(
        #     subject='Your New OTP for Login',
        #     body='Please view this email in HTML format to see your OTP.',  # Fallback for plain text
        #     from_email='krishirent80@gmail.com',
        #     to=[email],
        # )
        # email_message.attach_alternative(html_content, "text/html")
        # email_message.send()

        messages.success(request, "A new OTP has been generated.")
        return render(request, 'seller/verify_otp.html', {
            'new_otp': otp,
            'email': email
        })

    except Seller.DoesNotExist:
        messages.error(request, "Error occurred. Please try again.")
        return redirect('email_login')

def home(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return redirect('email_login')

    seller = Seller.objects.get(id=seller_id)

    # Set username if not already set
    if not seller.username:
        seller.username = ''.join(filter(str.isalpha, seller.email.split('@')[0]))
        seller.save()

    if request.method == 'POST':
        phone = request.POST.get('phone')
        if not phone or len(phone) != 10 or not phone.isdigit():
            messages.error(request, "Phone number must be exactly 10 digits.")
            return redirect('home')
        
        seller.phone = phone

        lat = request.POST.get('latitude')
        lon = request.POST.get('longitude')
        location = request.POST.get('location')

        # Only update lat/lon/location if provided (i.e., if " Get Location" was clicked)
        if lat and lon:
            try:
                seller.latitude = float(lat)
                seller.longitude = float(lon)
            except ValueError:
                pass  # Ignore invalid float conversion

        if location:
            seller.location = location

        seller.save()

    # Get unread notification count
    seller_unread_count = SellerNotification.objects.filter(seller=seller, is_read=False).count()

    # Calculate Stats
    # 1. Active Listings
    active_listings_count = Equipment.objects.filter(seller=seller, is_approved=True).count()

    # 2. Pending Requests
    pending_requests_count = EquipmentRequest.objects.filter(equipment__seller=seller, status='pending').count()

    # 3. Food Products
    food_products_count = FoodProduct.objects.filter(seller=seller, is_approved=True).count()

    # 4. Total Earnings
    # Rental earnings (sum of payments for approved/returned requests where deposit was paid)
    rental_earnings = EquipmentRequest.objects.filter(
        equipment__seller=seller, 
        deposit_paid=True
    ).aggregate(total=Sum('payment__amount'))['total'] or 0

    # Food earnings
    food_earnings = FoodPayment.objects.filter(
        food_product__seller=seller
    ).aggregate(total=Sum('amount_paid'))['total'] or 0

    total_earnings = rental_earnings + food_earnings

    context = {
        'seller': seller,
        'seller_unread_count': seller_unread_count,
        'active_listings_count': active_listings_count,
        'pending_requests_count': pending_requests_count,
        'food_products_count': food_products_count,
        'total_earnings': total_earnings,
    }

    return render(request, 'seller/home.html', context)


def logout(request):
    request.session.flush()
    auth_logout(request)
    return redirect('email_login')

def add_equipment(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return redirect('email_login')

    try:
        seller = Seller.objects.get(id=seller_id)
    except Seller.DoesNotExist:
        return redirect('email_login')

    if request.method == 'POST':
        # Block submission if profile incomplete
        if not seller.phone or not seller.location:
            return render(request, 'incomplete_profile.html')

        name = request.POST.get('name')
        brand = request.POST.get('brand')
        model = request.POST.get('model')
        description = request.POST.get('description')
        rent_price = request.POST.get('rent_price') or None
        ownership_proof = request.FILES.get('ownership_proof')

        equipment = Equipment.objects.create(
            seller=seller,
            name=name,
            brand=brand,
            model=model,
            description=description,
            rent_price_per_day=rent_price,
            ownership_proof=ownership_proof
        )

        for img in request.FILES.getlist('images'):
            EquipmentImage.objects.create(equipment=equipment, image=img)

        # Create in-app notification for admin
        AdminNotification.objects.create(
            message=f"New Equipment Request: {seller.username} has submitted '{equipment.name}' (Code: {equipment.equipment_code}) for approval.",
            link='/manage/approve/'  # Link to admin approval page
        )

        return redirect('equipment_success')

    # Get unread notification count
    seller_unread_count = SellerNotification.objects.filter(seller=seller, is_read=False).count()

    context = {
        'seller': seller,
        'seller_unread_count': seller_unread_count
    }

    return render(request, 'Seller/add_equipment.html', context)

def equipment_success(request):
    return render(request, 'seller/success.html')

def manage_equipment(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return redirect('email_login')

    if request.method == 'POST':
        equipment_id = request.POST.get('equipment_id')
        equipment = get_object_or_404(Equipment, id=equipment_id, seller_id=seller_id)

        # Update fields
        equipment.name = request.POST.get('name')
        equipment.brand = request.POST.get('brand')
        equipment.model = request.POST.get('model')
        equipment.description = request.POST.get('description')
        if equipment.is_for_rent:
            equipment.rent_price_per_day = request.POST.get('rent_price_per_day') or None
        equipment.save()

        # Handle additional image uploads
        for img in request.FILES.getlist('images'):
            EquipmentImage.objects.create(equipment=equipment, image=img)

        return redirect('manage_equipment')

    base_qs = Equipment.objects.filter(seller_id=seller_id, is_approved=True)
    equipments = base_qs.order_by('-created_at')

    seller = Seller.objects.get(id=seller_id)
    # Get unread notification count
    seller_unread_count = SellerNotification.objects.filter(seller=seller, is_read=False).count()

    context = {
        'equipments': equipments,
        'seller_unread_count': seller_unread_count,
        'seller': seller
    }

    return render(request, 'seller/manage_equipment.html', context)

def delete_equipment(request, equipment_id):
    seller_id = request.session.get('seller_id')
    equipment = get_object_or_404(Equipment, id=equipment_id, seller_id=seller_id)

    # Delete associated images from folder
    for img in equipment.images.all():
        img_path = os.path.join(settings.MEDIA_ROOT, str(img.image))
        if os.path.exists(img_path):
            os.remove(img_path)
        img.delete()

    # Delete ownership proof file from folder
    if equipment.ownership_proof and equipment.ownership_proof.name:
        proof_path = os.path.join(settings.MEDIA_ROOT, equipment.ownership_proof.name)
        if os.path.exists(proof_path):
            os.remove(proof_path)

    # Delete equipment from DB
    equipment.delete()

    return redirect('manage_equipment')

@require_POST
@csrf_protect
def delete_equipment_image(request):
    """
    Simple seller-based image deletion
    """
    try:
        # Check seller session
        seller_id = request.session.get('seller_id')
        if not seller_id:
            return JsonResponse({
                'success': False,
                'message': 'Please log in as a seller'
            })
        
        # Get image ID
        image_id = request.POST.get('image_id')
        if not image_id:
            return JsonResponse({
                'success': False,
                'message': 'Image ID required'
            })
        
        # Get image and verify ownership
        image = get_object_or_404(EquipmentImage, id=image_id)
        equipment = get_object_or_404(Equipment, id=image.equipment.id, seller_id=seller_id)
        
        # Delete file and database record
        if image.image:
            file_path = image.image.path
            if os.path.exists(file_path):
                os.remove(file_path)
                print(f"Deleted file: {file_path}")
        
        image.delete()
        print(f"Deleted image from equipment: {equipment.name}")
        
        return JsonResponse({
            'success': True,
            'message': 'Image deleted successfully'
        })
        
    except Equipment.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'Permission denied or equipment not found'
        })
    except Exception as e:
        print(f"Error: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': 'Failed to delete image'
        })

def blocked_page(request):
    email = request.session.get('blocked_email')
    return render(request, 'seller/blocked.html', {'email': email})


# -------------------- RENTAL REQUESTS --------------------
def rental_requests_view(request):
    seller_email = request.session.get('email')
    if not seller_email:
        return redirect('index')

    try:
        seller = Seller.objects.get(email=seller_email)
    except Seller.DoesNotExist:
        return redirect('index')

    # Get all requests with related data in a single query
    requests = EquipmentRequest.objects.select_related(
        'buyer', 'equipment', 'equipment__seller'
    ).prefetch_related(
        'equipment__images'  # Prefetch related images
    ).filter(
        equipment__seller=seller
    ).order_by('-timestamp')
    
    # Add calculated fields for each request
    enhanced_requests = []
    for req in requests:
        # Calculate rental duration
        duration = (req.to_date - req.from_date).days + 1  # +1 to include both start and end days
        
        # Calculate total cost if rent_price_per_day exists
        total_cost = None
        if req.equipment.rent_price_per_day:
            total_cost = req.equipment.rent_price_per_day * duration
        
        # Add calculated fields to request object
        req.rental_duration = duration
        req.total_cost = total_cost
        enhanced_requests.append(req)
    
    # Calculate summary statistics
    total_requests = requests.count()
    pending_requests = requests.filter(status='pending').count()
    approved_requests = requests.filter(status='approved').count()
    rejected_requests = requests.filter(status='rejected').count()
    paid_deposits = requests.filter(deposit_paid=True).count()
    
    context = {
        'requests': enhanced_requests,
        'seller': seller,
        'summary': {
            'total': total_requests,
            'pending': pending_requests,
            'approved': approved_requests,
            'rejected': rejected_requests,
            'paid_deposits': paid_deposits,
        }
    }
    
    return render(request, 'seller/equipment_requests.html', context)

def update_rental_request_status(request, request_id, action):
    req = get_object_or_404(EquipmentRequest, id=request_id)
    
    # Ensure the request belongs to the logged-in seller
    seller_email = request.session.get('email')
    if not seller_email or req.equipment.seller.email != seller_email:
        return redirect('index')

    if action in ['approve', 'reject']:
        if action == 'approve':
            req.status = 'approved'
            req.save()

            BuyerNotification.objects.create(
                buyer=req.buyer,
                equipment_request=req,
                message=f"Your rental request for '{req.equipment.name}' was accepted by {req.equipment.seller.username}. Please proceed to pay the deposit amount.",
                link=f"/buyer/pay-deposit/{req.id}/"
            )

        else: # action == 'reject'
            req.status = 'rejected'
            req.save() # Save status before creating notification

            BuyerNotification.objects.create(
                buyer=req.buyer,
                equipment_request=req,
                message=f"Your rental request for '{req.equipment.name}' was rejected by {req.equipment.seller.username}."
            )
            # Delete from DB if rejected
            req.delete()
            messages.success(request, 'Rental request rejected and removed.')
            return redirect('rental_requests_view')

        messages.success(request, f'Rental request {action}d successfully.')
        return redirect('rental_requests_view')

    # Handle equipment return and fine/refund computation
    if action == 'returned':
        # Ensure only the owner and valid state
        if req.status != 'approved' or not req.deposit_paid:
            messages.error(request, 'Return can be marked only after approval and deposit payment.')
            return redirect('rental_requests_view')

        if getattr(req, 'is_returned', False):
            messages.info(request, 'This request is already marked as returned.')
            return redirect('rental_requests_view')

        # Determine return date (today)
        return_date = timezone.now().date()
        # Late days calculation
        late_days = (return_date - req.to_date).days
        late_days = late_days if late_days > 0 else 0

        # Get deposit amount from Payment record (fallback to 5000 if absent)
        deposit_amount = Decimal('5000.00')
        try:
            payment = req.payment
            if payment and payment.amount:
                deposit_amount = payment.amount
        except Exception:
            pass

        # Per-day fine should be the equipment's rent per day (fallback to 200.00)
        try:
            rent_per_day = getattr(req.equipment, 'rent_price_per_day', None)
            if rent_per_day is not None:
                per_day_fine = Decimal(str(rent_per_day))
            else:
                per_day_fine = Decimal('200.00')
        except Exception:
            per_day_fine = Decimal('200.00')

        fine_amount = per_day_fine * late_days
        refund_amount = deposit_amount - fine_amount
        if refund_amount < Decimal('0'):
            refund_amount = Decimal('0.00')

        # Update request return fields
        req.is_returned = True
        req.returned_at = return_date
        req.fine_amount = fine_amount
        req.refund_amount = refund_amount
        req.status = 'returned'
        req.save()

        # Create notification for return
        BuyerNotification.objects.create(
            buyer=req.buyer,
            equipment_request=req,
            message=f"Your rental '{req.equipment.name}' has been marked as returned. Refund/Fine details have been processed."
        )

        messages.success(request, 'Marked as returned. Refund/Fine details have been processed.')
        return redirect('rental_requests_view')

    return redirect('rental_requests_view')

# -------------------- UPDATE TO_DATE (Extend/Reduce) --------------------
@require_POST
@csrf_protect
def update_rental_to_date(request, request_id):
    """Allow seller to increase or decrease the to_date for a rental request.
    Constraints:
    - Seller must own the equipment for the request.
    - Request status must be 'approved' and deposit must be paid.
    - New to_date must be a valid date and not before from_date.
    """
    req = get_object_or_404(EquipmentRequest, id=request_id)

    # Ensure the request belongs to the logged-in seller
    seller_email = request.session.get('email')
    if not seller_email or req.equipment.seller.email != seller_email:
        messages.error(request, 'Unauthorized access.')
        return redirect('rental_requests_view')

    # Only allow update if approved and deposit paid
    if req.status != 'approved' or not req.deposit_paid:
        messages.error(request, 'To date can be updated only after approval and deposit payment.')
        return redirect('rental_requests_view')

    new_to_date_str = request.POST.get('to_date')
    if not new_to_date_str:
        messages.error(request, 'Please provide a valid to date.')
        return redirect('rental_requests_view')

    try:
        # Expecting format YYYY-MM-DD from HTML date input
        new_to_date = datetime.datetime.strptime(new_to_date_str, '%Y-%m-%d').date()
    except ValueError:
        messages.error(request, 'Invalid date format. Use YYYY-MM-DD.')
        return redirect('rental_requests_view')

    # Validate logical order
    if new_to_date < req.from_date:
        messages.error(request, 'To date cannot be earlier than from date.')
        return redirect('rental_requests_view')

    old_to_date = req.to_date
    if new_to_date == old_to_date:
        messages.info(request, 'No change detected in to date.')
        return redirect('rental_requests_view')

    # Update and notify buyer
    req.to_date = new_to_date
    req.save()

    try:
        BuyerNotification.objects.create(
            buyer=req.buyer,
            equipment_request=req,
            message=(
                f"Rental period updated for '{req.equipment.name}'. "
                f"New to date: {new_to_date.strftime('%Y-%m-%d')} (previously {old_to_date.strftime('%Y-%m-%d')})."
            ),
            is_popup_shown=True  # Do not show popup for date updates
        )
    except Exception as e:
        # Log but don't block UX
        print(f"Failed to create buyer notification: {e}")

    messages.success(request, 'To date updated successfully.')
    return redirect('rental_requests_view')

def booked_equipments_view(request):
    """Show all booked equipments for the logged-in seller.
    Includes:
    - Active bookings: approved and deposit paid
    - Returned bookings: status returned
    """
    seller_email = request.session.get('email')
    if not seller_email:
        return redirect('index')

    try:
        seller = Seller.objects.get(email=seller_email)
    except Seller.DoesNotExist:
        return redirect('index')

    qs = EquipmentRequest.objects.select_related(
        'buyer', 'equipment', 'equipment__seller'
    ).prefetch_related('equipment__images').filter(
        equipment__seller=seller
    )

    # Active (approved + deposit paid) or returned
    active_qs = qs.filter(status='approved', deposit_paid=True)
    returned_qs = qs.filter(status='returned')

    # Combine and order (fallback if timestamp not present)
    try:
        requests = (active_qs | returned_qs).order_by('-timestamp')
    except Exception:
        requests = (active_qs | returned_qs).order_by('-id')

    # Enhance with computed fields
    for req in requests:
        try:
            req.rental_duration = (req.to_date - req.from_date).days + 1
        except Exception:
            req.rental_duration = None
        # Show first image if available
        try:
            first_img = req.equipment.images.first()
            req.first_image_url = first_img.image.url if first_img and hasattr(first_img.image, 'url') else None
        except Exception:
            req.first_image_url = None

    summary = {
        'active': active_qs.count(),
        'returned': returned_qs.count(),
        'total': active_qs.count() + returned_qs.count(),
    }

    context = {
        'requests': requests,
        'seller': seller,
        'summary': summary,
    }

    return render(request, 'seller/booked_equipments.html', context)

@csrf_exempt
def chatbot_view(request):
    """Enhanced chatbot view with better session management"""
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return JsonResponse({
            'response': 'Unauthorized. Please login to access the chatbot.',
            'redirect': True
        }, status=401)

    if request.method == 'POST':
        message = request.POST.get('message', '')
        
        # Log user interaction for analytics (optional)
        try:
            # You can add logging here if needed
            pass
        except Exception as e:
            print(f"Logging error: {e}")
        
        return process_chatbot_message(request, message)
    
    return JsonResponse({'response': 'Send a message via POST.'})

@csrf_exempt 
def upload_file(request):
    """Enhanced file upload with validation and error handling"""
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return JsonResponse({
            'response': 'Unauthorized. Please login to upload files.',
            'error': True
        }, status=401)

    if request.method == 'POST' and request.FILES:
        state = request.session.get('chat_state')
        data = request.session.get('equipment_data', {})
        fs = FileSystemStorage()

        uploaded_file = request.FILES['file']
        
        # Enhanced file validation
        max_file_size = 10 * 1024 * 1024  # 10MB
        if uploaded_file.size > max_file_size:
            return JsonResponse({
                'response': 'File too large. Please upload files smaller than 10MB.',
                'error': True
            })

        if state == 'ownership_proof':
            # Validate file type for ownership proof
            allowed_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.gif']
            file_extension = os.path.splitext(uploaded_file.name)[1].lower()
            
            if file_extension not in allowed_extensions:
                return JsonResponse({
                    'response': f'Invalid file type. Please upload PDF or image files only.',
                    'error': True
                })
            
            try:
                # Create directory if it doesn't exist
                proof_dir = 'equipment/proof_of_ownership'
                os.makedirs(os.path.join(fs.location, proof_dir), exist_ok=True)
                
                # Save file with timestamp to avoid conflicts
                import time
                timestamp = str(int(time.time()))
                filename = f"{timestamp}_{uploaded_file.name}"
                file_path = fs.save(os.path.join(proof_dir, filename), uploaded_file)
                
                data['ownership_proof'] = file_path
                request.session['equipment_data'] = data
                request.session['chat_state'] = 'equipment_images'
                
                return JsonResponse({
                    'response': '✅ Ownership proof uploaded successfully! Now upload equipment images (you can select multiple images at once).',
                    'file_path': file_path,
                    'next_step': 'equipment_images'
                })
            except Exception as e:
                return JsonResponse({
                    'response': f'❌ Error uploading ownership proof: {str(e)}',
                    'error': True
                })

        elif state == 'equipment_images':
            # Validate image files
            allowed_image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']
            file_extension = os.path.splitext(uploaded_file.name)[1].lower()
            
            if file_extension not in allowed_image_extensions:
                return JsonResponse({
                    'response': f'Invalid image type. Please upload JPG, PNG, or GIF images only.',
                    'error': True
                })
            
            try:
                # Create directory if it doesn't exist
                folder = 'equipment/rent_and_sell'
                os.makedirs(os.path.join(fs.location, folder), exist_ok=True)
                
                # Save image with timestamp
                import time
                timestamp = str(int(time.time()))
                filename = f"{timestamp}_{uploaded_file.name}"
                image_path = fs.save(os.path.join(folder, filename), uploaded_file)
                
                # Initialize equipment_images list if not exists
                if 'equipment_images' not in data:
                    data['equipment_images'] = []
                
                data['equipment_images'].append(image_path)
                request.session['equipment_data'] = data
                
                total_images = len(data['equipment_images'])
                return JsonResponse({
                    'response': f'📸 Image uploaded successfully! Total: {total_images} image(s)',
                    'image_path': image_path,
                    'total_images': total_images
                })
            except Exception as e:
                return JsonResponse({
                    'response': f'❌ Error uploading image: {str(e)}',
                    'error': True
                })
        else:
            return JsonResponse({
                'response': '❌ Invalid upload state. Please restart the process.',
                'error': True
            })

    return JsonResponse({
        'response': '❌ No file uploaded or invalid request method.',
        'error': True
    })

def chat_interface(request):
    """Enhanced chat interface with better user experience"""
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return redirect('email_login')

    # Get username with fallback chain
    username = request.session.get('username')
    
    if not username:
        try:
            seller = Seller.objects.get(id=seller_id)
            # Create a user-friendly username
            if seller.username:
                username = seller.username
            elif seller.first_name and seller.last_name:
                username = f"{seller.first_name} {seller.last_name}"
            elif seller.first_name:
                username = seller.first_name
            elif seller.email:
                username = seller.email.split('@')[0].title()
            else:
                username = "User"
            
            # Store in session for future use
            request.session['username'] = username
        except Seller.DoesNotExist:
            username = "User"

    # Get greeting based on time
    hour = datetime.datetime.now().hour
    if hour < 12:
        greeting = "Good Morning"
    elif hour < 17:
        greeting = "Good Afternoon"
    else:
        greeting = "Good Evening"

    # Check if user has ongoing registration
    ongoing_registration = False
    chat_state = request.session.get('chat_state', 'start')
    if chat_state not in ['start', 'ask_name']:
        ongoing_registration = True

    # Get user's equipment count for context
    try:
        seller = Seller.objects.get(id=seller_id)
        equipment_count = Equipment.objects.filter(seller=seller).count()
        pending_count = Equipment.objects.filter(seller=seller, is_approved=False).count()
    except:
        equipment_count = 0
        pending_count = 0

    context = {
        'username': username,
        'greeting': greeting,
        'ongoing_registration': ongoing_registration,
        'equipment_count': equipment_count,
        'pending_count': pending_count,
        'seller_id': seller_id
    }

    return render(request, 'seller/chatbot.html', context)

# Additional utility functions for enhanced functionality

def get_chat_analytics(request):
    """Get chat analytics for admin dashboard (optional)"""
    if not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    try:
        # You can implement analytics here
        analytics_data = {
            'total_chats': 0,
            'completed_registrations': 0,
            'abandoned_chats': 0,
            'common_issues': []
        }
        return JsonResponse(analytics_data)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def export_chat_logs(request):
    """Export chat logs for analysis (optional)"""
    if not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    # Implement chat log export functionality if needed
    return JsonResponse({'message': 'Export functionality not implemented yet'})

def clear_abandoned_sessions(request):
    """Clear abandoned chat sessions (can be run as a cron job)"""
    if not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    try:
        # Clear sessions older than 24 hours
        from django.contrib.sessions.models import Session
        from django.utils import timezone
        import datetime
        
        cutoff_time = timezone.now() - datetime.timedelta(hours=24)
        expired_sessions = Session.objects.filter(expire_date__lt=cutoff_time)
        
        cleared_count = 0
        for session in expired_sessions:
            session_data = session.get_decoded()
            if 'chat_state' in session_data and session_data['chat_state'] != 'start':
                session.delete()
                cleared_count += 1
        
        return JsonResponse({
            'message': f'Cleared {cleared_count} abandoned chat sessions',
            'cleared_count': cleared_count
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

# -------------------- FOOD PRODUCT VIEWS --------------------

def add_food_product(request):
    """Add a new food product"""
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return redirect('email_login')
    
    try:
        seller = Seller.objects.get(id=seller_id)
    except Seller.DoesNotExist:
        return redirect('email_login')
    
    if request.method == 'POST':
        # Check if profile is complete
        if not seller.phone or not seller.location:
            messages.error(request, 'Please complete your profile before adding products.')
            return redirect('home')
        
        # Get form data
        product_name = request.POST.get('product_name')
        quantity_kg = request.POST.get('quantity_kg')
        price_per_kg = request.POST.get('price_per_kg')
        description = request.POST.get('description', '')
        crop_grown_date = request.POST.get('crop_grown_date')

        # Server-side date validation (last 30 days only)
        if crop_grown_date:
            try:
                grown_date = datetime.datetime.strptime(crop_grown_date, '%Y-%m-%d').date()
                today = datetime.date.today()
                one_month_ago = today - datetime.timedelta(days=30)
                
                if grown_date > today:
                    messages.error(request, 'Crop grown date cannot be in the future.')
                    return redirect('add_food_product')
                if grown_date < one_month_ago:
                    messages.error(request, 'Crop grown date cannot be older than one month.')
                    return redirect('add_food_product')
            except ValueError:
                pass
        
        # Create food product
        product = FoodProduct.objects.create(
            seller=seller,
            product_name=product_name,
            quantity_kg=quantity_kg,
            price_per_kg=price_per_kg,
            description=description,
            # New Fields
            shelf_life=request.POST.get('shelf_life'),
            crop_grown_date=request.POST.get('crop_grown_date'),
            used_by_date=request.POST.get('used_by_date')
        )
        
        # Handle images
        for img in request.FILES.getlist('product_images'):
            FoodProductImage.objects.create(product=product, image=img)
        
        # Create in-app notification for admin
        AdminNotification.objects.create(
            message=f"New Food Product: {seller.username} has submitted '{product.product_name}' (Code: {product.product_code}) for approval.",
            link='/manage/food-approval/'
        )

        messages.success(request, 'Food product submitted for approval successfully!')
        return redirect('manage_food_products')
    
    # Get unread notification count
    seller_unread_count = SellerNotification.objects.filter(seller=seller, is_read=False).count()
    
    context = {
        'seller': seller,
        'seller_unread_count': seller_unread_count
    }
    
    return render(request, 'seller/add_food_product.html', context)

def manage_food_products(request):
    """Manage seller's food products"""
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return redirect('email_login')
    
    try:
        seller = Seller.objects.get(id=seller_id)
    except Seller.DoesNotExist:
        return redirect('email_login')
    
    # Get only approved products
    products = FoodProduct.objects.filter(
        seller=seller,
        is_approved=True
    ).annotate(
        available_quantity=F('quantity_kg') - F('sold_quantity')
    ).prefetch_related('images').order_by('-created_at')
    
    # Get unread notification count
    seller_unread_count = SellerNotification.objects.filter(seller=seller, is_read=False).count()
    
    return render(request, 'seller/manage_food_products.html', {
        'products': products,
        'seller': seller,
        'seller_unread_count': seller_unread_count
    })

def edit_food_product(request, product_id):
    """Edit an existing food product"""
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return redirect('email_login')
    
    product = get_object_or_404(FoodProduct, id=product_id, seller_id=seller_id)
    
    if request.method == 'POST':
        # Update fields
        product.product_name = request.POST.get('product_name')
        product.quantity_kg = request.POST.get('quantity_kg')
        product.price_per_kg = request.POST.get('price_per_kg')
        product.description = request.POST.get('description', '')
        
        import datetime
        crop_grown_date = request.POST.get('crop_grown_date')
        if crop_grown_date:
            try:
                grown_date = datetime.datetime.strptime(crop_grown_date, '%Y-%m-%d').date()
                today = datetime.date.today()
                one_month_ago = today - datetime.timedelta(days=30)
                
                if grown_date > today:
                    messages.error(request, 'Crop grown date cannot be in the future.')
                    return redirect('edit_food_product', product_id=product_id)
                if grown_date < one_month_ago:
                    messages.error(request, 'Crop grown date cannot be older than one month.')
                    return redirect('edit_food_product', product_id=product_id)
            except ValueError:
                messages.error(request, 'Invalid crop grown date format.')
                return redirect('edit_food_product', product_id=product_id)

        used_by_date = request.POST.get('used_by_date')
        if used_by_date:
            try:
                ub_date = datetime.datetime.strptime(used_by_date, '%Y-%m-%d').date()
                if ub_date < datetime.date.today():
                    messages.error(request, 'Used by date cannot be in the past.')
                    return redirect('edit_food_product', product_id=product_id)
            except ValueError:
                messages.error(request, 'Invalid used by date format.')
                return redirect('edit_food_product', product_id=product_id)
        
        # New Fields
        product.shelf_life = request.POST.get('shelf_life')
        product.crop_grown_date = crop_grown_date
        product.used_by_date = used_by_date
            
        product.save()
        
        # Handle additional images
        for img in request.FILES.getlist('product_images'):
            FoodProductImage.objects.create(product=product, image=img)
        
        messages.success(request, 'Food product updated successfully!')
        return redirect('manage_food_products')
    
    try:
        seller = Seller.objects.get(id=seller_id)
    except Seller.DoesNotExist:
        return redirect('email_login')
    
    unread_count = SellerNotification.objects.filter(seller=seller, is_read=False).count()
    
    return render(request, 'seller/edit_food_product.html', {
        'product': product,
        'seller': seller,
        'seller_unread_count': unread_count
    })

def delete_food_product(request, product_id):
    """Delete a food product"""
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return redirect('email_login')
    
    product = get_object_or_404(FoodProduct, id=product_id, seller_id=seller_id)
    
    # Delete associated images from filesystem
    for img in product.images.all():
        img_path = os.path.join(settings.MEDIA_ROOT, str(img.image))
        if os.path.exists(img_path):
            os.remove(img_path)
        img.delete()
    
    # Delete product from database
    product.delete()
    
    messages.success(request, 'Food product deleted successfully!')
    return redirect('manage_food_products')

@require_POST
@csrf_protect
def delete_food_product_image(request):
    """
    Simple seller-based food image deletion
    """
    try:
        # Check seller session
        seller_id = request.session.get('seller_id')
        if not seller_id:
            return JsonResponse({
                'success': False,
                'message': 'Please log in as a seller'
            })
        
        # Get image ID
        image_id = request.POST.get('image_id')
        if not image_id:
            return JsonResponse({
                'success': False,
                'message': 'Image ID required'
            })
        
        # Get image and verify ownership
        image = get_object_or_404(FoodProductImage, id=image_id)
        product = get_object_or_404(FoodProduct, id=image.product.id, seller_id=seller_id)
        
        # Delete file and database record
        if image.image:
            file_path = image.image.path
            if os.path.exists(file_path):
                os.remove(file_path)
        
        image.delete()
        
        return JsonResponse({
            'success': True,
            'message': 'Image deleted successfully'
        })
        
    except FoodProduct.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'Permission denied or product not found'
        })
    except Exception as e:
        print(f"Error: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': 'Failed to delete image'
        })

def seller_notifications(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return redirect('email_login')
    
    seller = get_object_or_404(Seller, id=seller_id)
    notifications = SellerNotification.objects.filter(seller=seller)
    
    return render(request, 'seller/notifications.html', {
        'seller': seller,
        'notifications': notifications
    })

def seller_meetings(request):
    """Display all meetings scheduled with this seller"""
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return redirect('email_login')
    
    seller = get_object_or_404(Seller, id=seller_id)
    
    # Import Meeting model
    from manager.models import Meeting
    
    # Get all meetings for this seller
    meetings = Meeting.objects.filter(seller=seller).select_related('equipment', 'food_product').order_by('-scheduled_time')
    
    # Separate upcoming and past meetings
    now = timezone.now()
    upcoming_meetings = meetings.filter(scheduled_time__gte=now, status='scheduled')
    past_meetings = meetings.filter(scheduled_time__lt=now) | meetings.filter(status__in=['completed', 'cancelled'])
    
    return render(request, 'seller/meetings.html', {
        'seller': seller,
        'upcoming_meetings': upcoming_meetings,
        'past_meetings': past_meetings,
    })

def mark_seller_notification_read(request, notification_id):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return redirect('email_login')
    
    notification = get_object_or_404(SellerNotification, id=notification_id, seller__id=seller_id)
    notification.is_read = True
    notification.save()
    
    if notification.link:
        return redirect(notification.link)
    return redirect('seller_notifications')

def clear_seller_notifications(request):
    if 'seller_id' in request.session:
        seller_id = request.session['seller_id']
        SellerNotification.objects.filter(seller_id=seller_id).delete()
        messages.success(request, 'All notifications cleared successfully.')
    return redirect('seller_notifications')
