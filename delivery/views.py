from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import logout as auth_logout
from .models import DeliveryAgent, DeliveryTask
from .forms import DeliveryAgentCreationForm, DeliveryAgentProfileForm
from django.contrib.auth.hashers import make_password, check_password
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

# Admin Views
def admin_add_agent(request):
    if request.method == 'POST':
        form = DeliveryAgentCreationForm(request.POST)
        if form.is_valid():
            agent = form.save(commit=False)
            agent.password = make_password(form.cleaned_data['password'])
            agent.save()
            messages.success(request, 'Delivery Agent created successfully!')
            return redirect('admin_list_agents')
    else:
        form = DeliveryAgentCreationForm()
    return render(request, 'Admin/admin_add_agent_delivery.html', {'form': form})

def admin_list_agents(request):
    agents = DeliveryAgent.objects.all().order_by('-created_at')
    return render(request, 'Admin/admin_list_agents.html', {'agents': agents})

def admin_edit_agent(request, agent_id):
    agent = get_object_or_404(DeliveryAgent, id=agent_id)
    if request.method == 'POST':
        agent.name = request.POST.get('name')
        agent.email = request.POST.get('email')
        
        # Password logic: only update if not already changed by agent AND new password provided
        new_password = request.POST.get('password')
        if not agent.is_password_changed and new_password:
            agent.password = make_password(new_password)
            
        agent.save()
        messages.success(request, f'Agent {agent.name} updated successfully!')
    return redirect('admin_list_agents')

def admin_delete_agent(request, agent_id):
    if request.method == 'POST':
        agent = get_object_or_404(DeliveryAgent, id=agent_id)
        name = agent.name
        agent.delete()
        messages.success(request, f'Agent {name} deleted successfully!')
    return redirect('admin_list_agents')

# Agent Views
def agent_login(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        try:
            agent = DeliveryAgent.objects.get(email=email)
            if check_password(password, agent.password):
                request.session['agent_id'] = agent.id
                
                # Check for mandatory password change
                if not agent.is_password_changed:
                    return redirect('agent_change_password')
                    
                if not agent.is_profile_complete:
                    return redirect('agent_profile_update')
                return redirect('agent_dashboard')
            else:
                messages.error(request, 'Invalid password')
        except DeliveryAgent.DoesNotExist:
            messages.error(request, 'Agent not found')
            
    return render(request, 'delivery/agent_login.html')

def agent_change_password(request):
    agent_id = request.session.get('agent_id')
    if not agent_id:
        return redirect('agent_login')
        
    agent = get_object_or_404(DeliveryAgent, id=agent_id)
    
    # If password already changed, redirect to dashboard
    if agent.is_password_changed:
        return redirect('agent_dashboard')
    
    if request.method == 'POST':
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        if new_password and confirm_password:
            if new_password == confirm_password:
                if len(new_password) >= 6:
                    agent.password = make_password(new_password)
                    agent.is_password_changed = True
                    agent.save()
                    messages.success(request, 'Password changed successfully! Please complete your profile.')
                    
                    if not agent.is_profile_complete:
                        return redirect('agent_profile_update')
                    return redirect('agent_dashboard')
                else:
                    messages.error(request, 'Password must be at least 6 characters long.')
            else:
                messages.error(request, 'Passwords do not match.')
        else:
            messages.error(request, 'Please fill all fields.')
            
    return render(request, 'delivery/agent_change_password.html')

def agent_profile_update(request):
    agent_id = request.session.get('agent_id')
    if not agent_id:
        return redirect('agent_login')
        
    agent = get_object_or_404(DeliveryAgent, id=agent_id)
    
    # Enforce password change before profile update
    if not agent.is_password_changed:
        return redirect('agent_change_password')
    
    if request.method == 'POST':
        form = DeliveryAgentProfileForm(request.POST, request.FILES, instance=agent)
        if form.is_valid():
            agent = form.save(commit=False)
            agent.is_profile_complete = True
            agent.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('agent_dashboard')
    else:
        form = DeliveryAgentProfileForm(instance=agent)
        
    return render(request, 'delivery/agent_profile_update.html', {'form': form})

def agent_dashboard(request):
    agent_id = request.session.get('agent_id')
    if not agent_id:
        return redirect('agent_login')
        
    agent = get_object_or_404(DeliveryAgent, id=agent_id)
    
    # Enforce password change
    if not agent.is_password_changed:
        return redirect('agent_change_password')
    
    # Get assigned tasks
    pending_tasks = DeliveryTask.objects.filter(agent=agent, status='assigned')
    picked_up_tasks = DeliveryTask.objects.filter(agent=agent, status='picked_up')
    active_tasks = DeliveryTask.objects.filter(agent=agent, status='out_for_delivery')
    completed_tasks = DeliveryTask.objects.filter(agent=agent, status='delivered').order_by('-delivered_at')[:10]
    
    total_active_tasks = pending_tasks.count() + picked_up_tasks.count() + active_tasks.count()

    context = {
        'agent': agent,
        'pending_tasks': pending_tasks,
        'picked_up_tasks': picked_up_tasks,
        'active_tasks': active_tasks,
        'completed_tasks': completed_tasks,
        'total_active_tasks': total_active_tasks
    }
    return render(request, 'delivery/agent_dashboard.html', context)

import random
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings

def agent_update_status(request, task_id):
    agent_id = request.session.get('agent_id')
    if not agent_id:
        return redirect('agent_login')
        
    task = get_object_or_404(DeliveryTask, id=task_id, agent_id=agent_id)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        otp = request.POST.get('otp')
        
        if new_status == 'picked_up':
            task.status = 'picked_up'
            task.save()
            messages.success(request, 'Task marked as Picked Up.')
        
        elif new_status == 'out_for_delivery':
            task.status = 'out_for_delivery'
            
            # Generate OTP
            generated_otp = str(random.randint(100000, 999999))
            task.delivery_otp = generated_otp
            task.save()
            
            # Send Email
            buyer_email = None
            if task.equipment_request:
                buyer_email = task.equipment_request.buyer.email
            elif task.food_payment:
                # FoodPayment might have buyer relation or just email? 
                # Model check: FoodPayment -> buyer (ForeignKey to Buyer). Buyer has email.
                if task.food_payment.buyer:
                    buyer_email = task.food_payment.buyer.email
            
            # if buyer_email:
            #     subject = 'Your Delivery OTP - AgroConnect'
            #     
            #     # Get buyer name safely
            #     buyer_name = ''
            #     if task.equipment_request and task.equipment_request.buyer:
            #         buyer_name = task.equipment_request.buyer.name
            #     elif task.food_payment and task.food_payment.buyer:
            #         buyer_name = task.food_payment.buyer.name
            #         
            #     context = {
            #         'otp': generated_otp,
            #         'buyer_name': buyer_name,
            #         'expiry_time': '30'
            #     }
            #     html_content = render_to_string('delivery/delivery_otp_email.html', context)
            #     text_content = strip_tags(html_content)
            #     
            #     email = EmailMultiAlternatives(
            #         subject,
            #         text_content,
            #         settings.EMAIL_HOST_USER,
            #         [buyer_email]
            #     )
            #     email.attach_alternative(html_content, "text/html")
            #     email.send(fail_silently=True)

            messages.success(request, f'Task status updated to Out for Delivery. Delivery OTP is {generated_otp}. Please provide this to the buyer.')
            
        elif new_status == 'delivered':
            if task.delivery_otp == otp:
                task.status = 'delivered'
                task.delivered_at = timezone.now()
                task.save()
                messages.success(request, 'Delivery confirmed successfully!')
            else:
                messages.error(request, 'Invalid OTP!')
                
    return redirect('agent_dashboard')

def agent_logout(request):
    request.session.flush()
    auth_logout(request)
    return redirect('agent_login')

# Valid Status transitions could be enforced here, but keeping it simple for now.

def admin_list_tasks(request):
    filter_type = request.GET.get('type', 'all')
    tasks = DeliveryTask.objects.all().order_by('-created_at')
    
    if filter_type == 'equipment':
        tasks = tasks.filter(equipment_request__isnull=False)
    elif filter_type == 'food':
        tasks = tasks.filter(food_payment__isnull=False)
        
    agents = DeliveryAgent.objects.filter(is_available=True, is_profile_complete=True)
    return render(request, 'Admin/admin_list_tasks.html', {
        'tasks': tasks, 
        'agents': agents, 
        'current_type': filter_type
    })

def admin_assign_task(request, task_id):
    if request.method == 'POST':
        task = get_object_or_404(DeliveryTask, id=task_id)
        agent_id = request.POST.get('agent_id')
        
        if agent_id:
            agent = get_object_or_404(DeliveryAgent, id=agent_id)
            
            if not agent.is_profile_complete:
                messages.error(request, f'Cannot assign task. Agent {agent.name} has an incomplete profile.')
                return redirect('admin_list_tasks')
                
            task.agent = agent
            task.status = 'assigned'
            task.save()
            messages.success(request, f'Task {task.id} assigned to {agent.name}')
        else:
            messages.error(request, 'Please select an agent.')
            
    return redirect('admin_list_tasks')

from django.core.management import call_command

def trigger_auto_assign(request):
    if request.method == 'POST':
        try:
            call_command('assign_tasks')
            messages.success(request, 'Auto-assignment process completed successfully.')
        except Exception as e:
            messages.error(request, f'Error running auto-assignment: {str(e)}')
            
    return redirect('admin_list_tasks')
