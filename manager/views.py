from django.shortcuts import render, redirect,get_object_or_404
from django.contrib import messages
from .models import Admin
from holder.models import Equipment, EquipmentImage, Seller, FoodProduct, SellerNotification
from django.conf import settings
import os
from django.core.mail import send_mail
from django.template.loader import render_to_string
from farmer.models import EquipmentRequest
from django.core.mail import EmailMessage
import json
from datetime import datetime, timedelta
from django.shortcuts import render, redirect
from django.db import connection
import random
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from django.contrib.auth.hashers import check_password
from django.utils.html import strip_tags
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from farmer.models import Payment
from holder.models import FoodPayment

def login_view(request):
    if request.method == 'POST':
        email = request.POST['email']
        password = request.POST['password']

        try:
            admin = Admin.objects.get(email=email)
            if check_password(password, admin.password):
                request.session['admin_id'] = admin.id
                request.session['admin_email'] = admin.email
                return redirect('dashboard_view')
            else:
                messages.error(request, 'Invalid email or password.')
        except Admin.DoesNotExist:
            messages.error(request, 'Invalid email or password.')
        return redirect('login')

    return render(request, 'Admin/login.html')

def dashboard_view(request):
    if 'admin_id' not in request.session:
        return redirect('login')
    
    # Get counts from the database
    with connection.cursor() as cursor:
        # Count sellers from holder_seller table
        cursor.execute("SELECT COUNT(*) FROM holder_seller")
        total_sellers = cursor.fetchone()[0]
        
        # Count buyers from farmer_buyer table
        cursor.execute("SELECT COUNT(*) FROM farmer_buyer")
        total_buyers = cursor.fetchone()[0]
        
        # Count total equipment from holder_equipment table
        cursor.execute("SELECT COUNT(*) FROM holder_equipment")
        total_equipments = cursor.fetchone()[0]
        
        # Get monthly equipment data starting from June 2025 (rentals only)
        cursor.execute("""
            SELECT 
                DATE_FORMAT(created_at, '%Y-%m') as month,
                'rent' as type,
                COUNT(*) as count
            FROM holder_equipment 
            WHERE created_at >= '2025-06-01'
            AND is_for_rent = 1
            GROUP BY DATE_FORMAT(created_at, '%Y-%m')
            ORDER BY month ASC
        """)
        
        monthly_raw_data = cursor.fetchall()

        # Count total food products
        cursor.execute("SELECT COUNT(*) FROM holder_foodproduct")
        total_food_products = cursor.fetchone()[0]
    
    # Process monthly data for the chart
    monthly_equipment_data = process_monthly_data(monthly_raw_data)

    # ── RECENT ACTIVITY & GROWTH CALCULATION ─────────────────────────────
    from farmer.models import Buyer
    from holder.models import Seller, Equipment, FoodProduct
    from datetime import timedelta
    from django.utils import timezone
    
    # 1. Fetch recent records
    recent_buyers = Buyer.objects.order_by('-otp_created_at')[:5]
    recent_sellers = Seller.objects.order_by('-created_at')[:5]
    recent_equipment = Equipment.objects.order_by('-created_at')[:5]
    recent_food = FoodProduct.objects.order_by('-created_at')[:5]
    
    activity_list = []
    
    # helper for time threshold (e.g., considered "New" if within 24 hours)
    now = timezone.now()
    
    for buyer in recent_buyers:
        activity_list.append({
            'type': 'buyer',
            'msg': 'New buyer registered',
            'time': buyer.otp_created_at,
            'status': 'New', # Display as New for recent buyers
            'status_class': 'status-new',
            'icon': 'fas fa-user',
            'color': '#6ba3be', # Sky blue
            'bg': 'rgba(107,163,190,0.1)'
        })
        
    for seller in recent_sellers:
        status = 'Approved' if getattr(seller, 'is_verified', True) else 'Pending' # Default to Approved since we don't have verification field yet
        status_class = 'status-approved' if status == 'Approved' else 'status-pending'
        activity_list.append({
            'type': 'seller',
            'msg': 'New seller registered',
            'time': seller.created_at,
            'status': status,
            'status_class': status_class,
            'icon': 'fas fa-store',
            'color': '#c9a84c', # Gold
            'bg': 'rgba(201,168,76,0.1)'
        })

    for eq in recent_equipment:
        status = 'Approved' if eq.is_approved else 'Pending'
        status_class = 'status-approved' if status == 'Approved' else 'status-pending'
        activity_list.append({
            'type': 'equipment',
            'msg': f"Equipment listed: {eq.name}",
            'time': eq.created_at,
            'status': status,
            'status_class': status_class,
            'icon': 'fas fa-tractor',
            'color': '#6b8f4a', # Earth/Green
            'bg': 'rgba(107,143,74,0.1)'
        })
        
    for fp in recent_food:
        status = 'Approved' if fp.is_approved else 'Pending'
        status_class = 'status-approved' if status == 'Approved' else 'status-pending'
        activity_list.append({
            'type': 'food',
            'msg': f"Food product listed: {fp.product_name}",
            'time': fp.created_at,
            'status': status,
            'status_class': status_class,
            'icon': 'fas fa-carrot',
            'color': '#c47a5a', # Terracotta
            'bg': 'rgba(196,122,90,0.1)'
        })
        
    # Sort by time descending and take top 10
    recent_activity = sorted(activity_list, key=lambda x: x['time'], reverse=True)[:6]
    
    # 2. Calculate Growth (Last 30 days vs Previous 30 days)
    # Since we can't easily get historical total counts without complex queries or history tables,
    # we'll calculate "New Users This Month" as a proxy for growth momentum.
    
    last_30_days = now - timedelta(days=30)
    
    new_sellers_count = Seller.objects.filter(created_at__gte=last_30_days).count()
    new_buyers_count = Buyer.objects.filter(otp_created_at__gte=last_30_days).count()
    new_users_total = new_sellers_count + new_buyers_count
    
    total_users = (total_sellers or 0) + (total_buyers or 0)
    
    growth_percent = 0
    if total_users > 0:
        # Growth rate = (New Users / Total Users) * 100 roughly represents recent expansion
        # Or more accurately: ((Current - Previous) / Previous) * 100
        # Previous Total = Total - New
        previous_total = total_users - new_users_total
        if previous_total > 0:
            growth_percent = (new_users_total / previous_total) * 100
        else:
            growth_percent = 100 # If all users are new, 100% growth (or infinite)
            
    # Round to 1 decimal
    growth_percent = round(growth_percent, 1)

    context = {
        'email': request.session['admin_email'],
        'total_sellers': total_sellers,
        'total_buyers': total_buyers,
        'total_equipments': total_equipments,
        'total_food_products': total_food_products,
        'monthly_equipment_data': json.dumps(monthly_equipment_data),
        'recent_activity': recent_activity,
        'growth_percent': growth_percent,
    }
    
    return render(request, 'Admin/dashboard_final_v3.html', context)

def process_monthly_data(raw_data):
    """Process raw monthly data into chart-ready format starting from June 2025"""
    
    # Generate months from June 2025 to current month
    start_date = datetime(2025, 6, 1)
    current_date = datetime.now()
    
    months = []
    current = start_date
    while current <= current_date:
        months.append(current.strftime('%Y-%m'))
        # Move to next month
        if current.month == 12:
            current = current.replace(year=current.year + 1, month=1)
        else:
            current = current.replace(month=current.month + 1)
    
    # Initialize data arrays
    rent_data = [0] * len(months)
    sell_data = [0] * len(months)
    
    # Create month labels for display
    month_labels = []
    for month in months:
        month_obj = datetime.strptime(month, '%Y-%m')
        month_labels.append(month_obj.strftime('%b %Y'))
    
    # Process raw data
    for row in raw_data:
        month, listing_type, count = row
        if month in months:
            month_index = months.index(month)
            if listing_type == 'rent':
                rent_data[month_index] = count
            elif listing_type == 'sell':
                sell_data[month_index] = count
    
    return {
        'labels': month_labels,
        'rent_data': rent_data,
        'sell_data': sell_data
    }

def logout_view(request):
    request.session.flush() 
    return redirect('login')

def admin_approval(request):
    if 'admin_id' not in request.session:
        return redirect('login')  # adjust if needed

    pending_equipment = Equipment.objects.filter(is_approved=False).select_related('seller')
    return render(request, 'Admin/approve.html', {
        'equipments': pending_equipment
    })

def approve_equipment(request, equipment_id):
    if 'admin_id' not in request.session:
        return redirect('login')

    try:
        equipment = Equipment.objects.get(id=equipment_id)
        equipment.is_approved = True
        equipment.save()

        # Create in-app notification for seller
        SellerNotification.objects.create(
            seller=equipment.seller,
            message=f"Good news! Your equipment '{equipment.name}' (Code: {equipment.equipment_code}) has been approved and is now live.",
            link='/manage-equipment/'  # Link to manage page
        )

    except Equipment.DoesNotExist:
        pass

    return redirect('admin_approval')

def reject_equipment(request, equipment_id):
    if 'admin_id' not in request.session:
        return redirect('login')

    try:
        equipment = Equipment.objects.get(id=equipment_id)
        seller_email = equipment.seller.email  # Save email before deleting

        # Delete all associated images
        for img in equipment.images.all():
            img_path = os.path.join(settings.MEDIA_ROOT, img.image.name)
            if os.path.exists(img_path):
                os.remove(img_path)
        equipment.images.all().delete()

        # Delete ownership proof
        if equipment.ownership_proof:
            proof_path = os.path.join(settings.MEDIA_ROOT, equipment.ownership_proof.name)
            if os.path.exists(proof_path):
                os.remove(proof_path)

        # Create in-app notification for seller
        SellerNotification.objects.create(
            seller=equipment.seller,
            message=f"Update: Your equipment '{equipment.name}' was not approved. Please review our guidelines and try again.",
            link='/add/'  # Link to add new equipment
        )

        equipment.delete()

    except Equipment.DoesNotExist:
        pass

    return redirect('admin_approval')

def admin_manage_equipment(request):
    if 'admin_id' not in request.session:
        return redirect('login')

    if request.method == 'POST':
        equipment_id = request.POST.get('equipment_id')
        equipment = get_object_or_404(Equipment, id=equipment_id, is_approved=True)

        equipment.name = request.POST.get('name')
        equipment.brand = request.POST.get('brand')
        equipment.model = request.POST.get('model')

        equipment.description = request.POST.get('description')
        if equipment.is_for_rent:
            equipment.rent_price_per_day = request.POST.get('rent_price_per_day') or None
        equipment.save()

        for img in request.FILES.getlist('images'):
            EquipmentImage.objects.create(equipment=equipment, image=img)

        return redirect('admin_manage_equipment')

    equipments = Equipment.objects.select_related('seller').filter(is_approved=True).order_by('-created_at')
    return render(request, 'Admin/manage.html', {'equipments': equipments})


def admin_delete_equipment(request, equipment_id):
    if 'admin_id' not in request.session:
        return redirect('login')

    equipment = get_object_or_404(Equipment, id=equipment_id)

    # Delete equipment images
    for img in equipment.images.all():
        if img.image and os.path.exists(img.image.path):
            os.remove(img.image.path)
        img.delete()

    # Delete ownership proof
    if equipment.ownership_proof and os.path.exists(equipment.ownership_proof.path):
        os.remove(equipment.ownership_proof.path)

    equipment.delete()

    return redirect('admin_manage_equipment')

def seller_list(request):
    if 'admin_id' not in request.session:
        return redirect('login')
    
    sellers = Seller.objects.all()
    return render(request, 'Admin/seller_list.html', {'sellers': sellers})

def toggle_block(request, seller_id):
    if 'admin_id' not in request.session:
        return redirect('login')
    
    seller = get_object_or_404(Seller, id=seller_id)
    seller.is_blocked = not seller.is_blocked
    seller.save()
    return redirect('seller_list')

def send_otp(email, request):
    otp = str(random.randint(100000, 999999))
    request.session['reset_otp'] = otp
    request.session['reset_otp_time'] = timezone.now().timestamp()
    
    # Render HTML email template
    html_message = render_to_string('Admin/otp.html', {
        'otp': otp,
        'email': email,
        'expiry_minutes': 5
    })
    
    # Create plain text version (fallback)
    plain_message = strip_tags(html_message)
    
    try:
        send_mail(
            subject='Your OTP for Password Reset',
            message=plain_message,
            html_message=html_message,  # HTML version
            from_email='your_email@example.com',  # Replace with your email
            recipient_list=[email],
            fail_silently=False,
        )
        return True
    except Exception as e:
        print(f"Email sending failed: {e}")
        return False

def forgot_reset_view(request):
    step = 'email'
    context = {}

    if request.method == 'POST':
        action = request.POST.get('action')

        # Step 1: Send OTP
        if action == 'send_email':
            email = request.POST.get('email')
            try:
                admin = Admin.objects.get(email=email)
                # Clear any existing session data when starting fresh
                request.session.pop('otp_verified', None)
                request.session.pop('reset_otp', None)
                request.session.pop('reset_otp_time', None)
                
                request.session['reset_email'] = email
                send_otp(email, request)
                step = 'otp'
            except Admin.DoesNotExist:
                messages.error(request, "Email is not registered.")
                step = 'email'

        # Step 2: Verify OTP
        elif action == 'verify_otp':
            user_otp = request.POST.get('otp')
            otp_sent = request.session.get('reset_otp')
            otp_time = request.session.get('reset_otp_time')

            if otp_sent and otp_time:
                if timezone.now().timestamp() - otp_time > 300:  # 5 minutes
                    messages.error(request, "OTP expired. Please resend.")
                    # Clear expired OTP data
                    request.session.pop('reset_otp', None)
                    request.session.pop('reset_otp_time', None)
                    step = 'otp'
                elif user_otp == otp_sent:
                    request.session['otp_verified'] = True
                    step = 'reset'
                else:
                    messages.error(request, "Invalid OTP.")
                    step = 'otp'
            else:
                messages.error(request, "OTP session expired. Try again.")
                # Clear session and start over
                request.session.flush()
                step = 'email'

        # Step 3: Resend OTP
        elif action == 'resend_otp':
            email = request.session.get('reset_email')
            if email:
                # Clear old OTP before sending new one
                request.session.pop('reset_otp', None)
                request.session.pop('reset_otp_time', None)
                send_otp(email, request)
                messages.success(request, "OTP resent successfully.")
                step = 'otp'
            else:
                messages.error(request, "Session expired. Enter email again.")
                request.session.flush()
                step = 'email'

        # Step 4: Reset Password
        elif action == 'reset_password':
            # Check if OTP was verified and is still valid
            if not request.session.get('otp_verified'):
                messages.error(request, "Session expired. Please start again.")
                request.session.flush()
                return redirect('forgot_reset_view')  # Redirect to start fresh
                
            password = request.POST.get('password')
            confirm_password = request.POST.get('confirm_password')
            if password != confirm_password:
                messages.error(request, "Passwords do not match.")
                step = 'reset'
            else:
                email = request.session.get('reset_email')
                try:
                    admin = Admin.objects.get(email=email)
                    admin.password = make_password(password)
                    admin.save()
                    # Clear all session data after successful reset
                    request.session.flush()
                    messages.success(request, "Password reset successfully.")
                    return redirect('login')  # Replace with your login page
                except Admin.DoesNotExist:
                    messages.error(request, "User not found.")
                    request.session.flush()
                    step = 'email'

    else:
        # GET request - always start from beginning (clear any existing session)
        request.session.flush()
        step = 'email'

    context['step'] = step
    return render(request, 'Admin/forgot_password.html', context)

# Food Product Approval View
def admin_food_approval(request):
    if 'admin_id' not in request.session:
        return redirect('login')
    
    # Get all pending food products
    pending_products = FoodProduct.objects.filter(is_approved=False).select_related('seller').prefetch_related('images').order_by('-created_at')
    
    context = {
        'pending_products': pending_products
    }
    
    return render(request, 'Admin/food_approval.html', context)


# Approve Food Product
def approve_food_product(request, product_id):
    if 'admin_id' not in request.session:
        return redirect('login')
    
    product = get_object_or_404(FoodProduct, id=product_id)
    product.is_approved = True
    product.save()
    
    # Create in-app notification for seller
    SellerNotification.objects.create(
        seller=product.seller,
        message=f"Congratulations! Your food product '{product.product_name}' (Code: {product.product_code}) has been approved.",
        link='/manage-food-products/'
    )
    
    messages.success(request, f'Food product {product.product_name} has been approved.')
    return redirect('admin_food_approval')


# Reject Food Product
def reject_food_product(request, product_id):
    if 'admin_id' not in request.session:
        return redirect('login')
    
    product = get_object_or_404(FoodProduct, id=product_id)
    seller_email = product.seller.email
    product_name = product.product_name
    
    # Send rejection email
    # Create in-app notification for seller
    SellerNotification.objects.create(
        seller=product.seller,
        message=f"Product Update: Your food product '{product_name}' (Code: {product.product_code}) was rejected.",
        link='/add-food-product/'
    )
    
    # Delete the product
    product.delete()
    messages.success(request, f'Food product {product_name} has been rejected and deleted.')
    return redirect('admin_food_approval')

from .models import AdminNotification, Meeting

def admin_notifications(request):
    if 'admin_id' not in request.session:
        return redirect('login')
    
    notifications = AdminNotification.objects.all()
    
    return render(request, 'Admin/notifications.html', {
        'notifications': notifications
    })

def mark_admin_notification_read(request, notification_id):
    if 'admin_id' not in request.session:
        return redirect('login')
    
    notification = get_object_or_404(AdminNotification, id=notification_id)
    notification.is_read = True
    notification.save()
    
    if notification.link:
        return redirect(notification.link)
    return redirect('admin_notifications')


# Google Meet Meeting Scheduling Views

def schedule_meeting_view(request, meeting_type, item_id):
    """Display meeting scheduling form"""
    if 'admin_id' not in request.session:
        return redirect('login')
    
    # Get the item (equipment or food product) and seller
    if meeting_type == 'equipment':
        item = get_object_or_404(Equipment, id=item_id)
        seller = item.seller
        item_name = item.name
    elif meeting_type == 'food':
        item = get_object_or_404(FoodProduct, id=item_id)
        seller = item.seller
        item_name = item.product_name
    else:
        messages.error(request, 'Invalid meeting type')
        return redirect('dashboard_view')
    
    context = {
        'meeting_type': meeting_type,
        'item': item,
        'item_name': item_name,
        'seller': seller,
        'item_id': item_id,
    }
    
    return render(request, 'Admin/schedule_meeting.html', context)


def create_meeting(request):
    """Handle meeting creation with Google Meet link generation"""
    if 'admin_id' not in request.session:
        return redirect('login')
    
    if request.method == 'POST':
        meeting_type = request.POST.get('meeting_type')
        item_id = request.POST.get('item_id')
        scheduled_date = request.POST.get('scheduled_date')
        scheduled_time = request.POST.get('scheduled_time')
        duration_minutes = int(request.POST.get('duration_minutes', 30))
        description = request.POST.get('description', '')
        meeting_mode = request.POST.get('meeting_mode', 'online')
        location = request.POST.get('location', '') if meeting_mode == 'offline' else ''
        
        # Validate required fields
        if not all([meeting_type, item_id, scheduled_date, scheduled_time]):
            messages.error(request, 'All fields are required')
            return redirect('schedule_meeting', meeting_type=meeting_type, item_id=item_id)
            
        if meeting_mode == 'offline' and not location:
            messages.error(request, 'Location is required for offline meetings')
            # Assuming we can redirect back with parameters or the user just has to refill. 
            # Ideally we pass back data but here we just redirect.
            return redirect('schedule_meeting', meeting_type=meeting_type, item_id=item_id)
        
        # Combine date and time
        from datetime import datetime
        scheduled_datetime_str = f"{scheduled_date} {scheduled_time}"
        scheduled_datetime = timezone.make_aware(
            datetime.strptime(scheduled_datetime_str, '%Y-%m-%d %H:%M')
        )
        
        # Validate that meeting is in the future
        if scheduled_datetime <= timezone.now():
            messages.error(request, 'Meeting must be scheduled for a future date and time')
            return redirect('schedule_meeting', meeting_type=meeting_type, item_id=item_id)
        
        # Get item and seller
        if meeting_type == 'equipment':
            item = get_object_or_404(Equipment, id=item_id)
            seller = item.seller
            title = f"Discussion: {item.name} - Approval"
        elif meeting_type == 'food':
            item = get_object_or_404(FoodProduct, id=item_id)
            seller = item.seller
            title = f"Discussion: {item.product_name} - Approval"
        else:
            messages.error(request, 'Invalid meeting type')
            return redirect('dashboard_view')
        
        # Try to create Google Meet link (only if online)
        google_meet_link = ''
        google_event_id = ''
        
        if meeting_mode == 'online':
            try:
                from .google_calendar import GoogleCalendarService
                
                meet_service = GoogleCalendarService()
                result = meet_service.create_meet_event(
                    title=title,
                    description=description or f"Meeting to discuss approval of {title}",
                    start_time=scheduled_datetime,
                    duration_minutes=duration_minutes,
                    attendee_emails=[seller.email]
                )
                
                if result:
                    google_meet_link = result['meet_link']
                    google_event_id = result['event_id']
                    print(f"✅ Google Meet link created: {google_meet_link}")
                else:
                    print("⚠️ Warning: Failed to create Google Meet link, but meeting will still be saved")
                    
            except Exception as e:
                print(f"⚠️ Warning: Error creating Google Meet link: {str(e)}, but meeting will still be saved")
        
        # Create meeting in database
        meeting = Meeting.objects.create(
            meeting_type=meeting_type,
            mode=meeting_mode,
            location=location,
            seller=seller,
            equipment=item if meeting_type == 'equipment' else None,
            food_product=item if meeting_type == 'food' else None,
            scheduled_time=scheduled_datetime,
            duration_minutes=duration_minutes,
            title=title,
            description=description,
            google_meet_link=google_meet_link,
            google_event_id=google_event_id,
            status='scheduled'
        )
        
        # Create notification for seller
        SellerNotification.objects.create(
            seller=seller,
            message=f"Meeting scheduled: {title} on {scheduled_datetime.strftime('%b %d, %Y at %I:%M %p')}",
            link='/seller/meetings/'
        )
        
        # Send email to seller
        try:
            from django.core.mail import EmailMultiAlternatives
            
            html_message = render_to_string('Admin/meeting_email.html', {
                'seller': seller,
                'meeting': meeting,
                'title': title,
                'scheduled_time': scheduled_datetime,
                'duration_minutes': duration_minutes,
                'google_meet_link': google_meet_link,
                'description': description,
            })
            plain_message = strip_tags(html_message)
            
            email = EmailMultiAlternatives(
                subject=f'Meeting Scheduled: {title}',
                body=plain_message,
                from_email=settings.EMAIL_HOST_USER,
                to=[seller.email]
            )
            email.attach_alternative(html_message, "text/html")
            email.send()
            
            print(f"✅ Meeting email sent successfully to {seller.email}")
            
        except Exception as e:
            print(f"⚠️ Email sending failed: {str(e)}")
            import traceback
            traceback.print_exc()
        
        messages.success(request, f'Meeting scheduled successfully with {seller.username}')
        return redirect('admin_meetings')
    
    return redirect('dashboard_view')


def admin_meetings_list(request):
    """Display list of all scheduled meetings"""
    if 'admin_id' not in request.session:
        return redirect('login')
    
    # Get all meetings, ordered by scheduled time
    meetings = Meeting.objects.select_related('seller', 'equipment', 'food_product').all()
    
    # Separate upcoming and past meetings
    now = timezone.now()
    upcoming_meetings = meetings.filter(scheduled_time__gte=now, status='scheduled')
    past_meetings = meetings.filter(scheduled_time__lt=now) | meetings.filter(status__in=['completed', 'cancelled'])
    
    context = {
        'upcoming_meetings': upcoming_meetings,
        'past_meetings': past_meetings,
    }
    
    return render(request, 'Admin/meetings_list.html', context)


def cancel_meeting(request, meeting_id):
    """Cancel a scheduled meeting"""
    if 'admin_id' not in request.session:
        return redirect('login')
    
    meeting = get_object_or_404(Meeting, id=meeting_id)
    
    # Cancel the Google Calendar event
    try:
        from .google_calendar import GoogleCalendarService
        meet_service = GoogleCalendarService()
        meet_service.cancel_meet_event(meeting.google_event_id)
    except Exception as e:
        print(f"Failed to cancel Google Calendar event: {e}")
    
    # Update meeting status
    meeting.status = 'cancelled'
    meeting.save()
    
    # Notify seller
    SellerNotification.objects.create(
        seller=meeting.seller,
        message=f"Meeting cancelled: {meeting.title}",
        link='/seller/meetings/'
    )
    
    messages.success(request, 'Meeting cancelled successfully')
    return redirect('admin_meetings')


def clear_admin_notifications(request):
    if 'admin_id' not in request.session:
        return redirect('login')
    AdminNotification.objects.all().delete()
    messages.success(request, 'All admin notifications cleared.')
    return redirect('admin_notifications')

def profit_analytics(request):
    if 'admin_id' not in request.session:
        return redirect('login')

    # Rent Payments (Platform Fees)
    # Using 'paid' as status based on plan, double check model if needed but plan said 'paid'
    rent_payments = Payment.objects.filter(status='paid') 
    total_rent_fee = rent_payments.aggregate(Sum('platform_fee'))['platform_fee__sum'] or 0

    # Food Payments (Platform Fees)
    # Using 'Success' as status based on holder/models.py
    food_payments = FoodPayment.objects.filter(status='Success')
    total_food_fee = food_payments.aggregate(Sum('platform_fee'))['platform_fee__sum'] or 0

    # Monthly Aggregation
    rent_monthly = Payment.objects.filter(status='paid').annotate(month=TruncMonth('created_at')).values('month').annotate(total=Sum('platform_fee')).order_by('month')
    food_monthly = FoodPayment.objects.filter(status='Success').annotate(month=TruncMonth('created_at')).values('month').annotate(total=Sum('platform_fee')).order_by('month')

    # Merge data
    all_months = set()
    rent_dict = {}
    food_dict = {}

    for item in rent_monthly:
        if item['month']:
            m_str = item['month'].strftime('%Y-%m')
            all_months.add(m_str)
            rent_dict[m_str] = float(item['total'])
    
    for item in food_monthly:
        if item['month']:
            m_str = item['month'].strftime('%Y-%m')
            all_months.add(m_str)
            food_dict[m_str] = float(item['total'])
            
    sorted_months = sorted(list(all_months))
    
    # If no data, defaults
    if not sorted_months:
        now = timezone.now()
        sorted_months = [now.strftime('%Y-%m')]

    labels = []
    rent_data = []
    food_data = []

    for m in sorted_months:
        dt = datetime.strptime(m, '%Y-%m')
        labels.append(dt.strftime('%B %Y'))
        rent_data.append(rent_dict.get(m, 0))
        food_data.append(food_dict.get(m, 0))

    context = {
        'total_rent_fee': total_rent_fee,
        'total_food_fee': total_food_fee,
        'graph_labels': json.dumps(labels),
        'rent_data': json.dumps(rent_data),
        'food_data': json.dumps(food_data),
    }

    return render(request, 'Admin/profit_analytics.html', context)
