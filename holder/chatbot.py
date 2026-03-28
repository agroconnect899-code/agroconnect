from django.http import JsonResponse
from .models import Equipment, EquipmentImage, Seller
from django.utils import timezone
import datetime
import re
from difflib import SequenceMatcher
import os
from django.conf import settings
from django.template.loader import render_to_string
from django.core.mail import send_mail

CHAT_FLOW = [
    'name', 'brand', 'model', 'condition', 'description',
    'rent_price',
    'ownership_proof', 'equipment_images', 'confirmation'
]

class NLPProcessor:
    """Enhanced NLP processing for the chatbot"""
    @staticmethod
    def similarity_ratio(a, b):
        """Calculate similarity between two strings"""
        return SequenceMatcher(None, a.lower(), b.lower()).ratio()

    @staticmethod
    def extract_intent_and_confidence(message):
        """Extract intent with confidence scoring"""
        message = message.lower().strip()
        intent_patterns = {
            'add_equipment': [
                (r'(can i|how do i|want to|need to|i want|i need).*(add|register|upload|list|submit).*(equipment|machine|machinery)', 0.95),
                (r'(add|register|upload|list|submit).*(equipment|machine|machinery)', 0.9),
                (r'(sell|rent).*(equipment|machine|machinery)', 0.85),
                (r'(equipment|machine|machinery).*(add|register|upload|list|submit)', 0.9),
                (r'(can i|how do i|want to|need to).*(equipment|machine|machinery)', 0.8),
                (r'(new|my).*(equipment|machine|machinery)', 0.7),
                (r'(construction|heavy|industrial).*(equipment|machinery)', 0.75),
            ],
            'delete_equipment': [ # New intent for deletion
                (r'(delete|remove|take down|del).*(equipment|machine|listing|item)', 0.95),
                (r'(i want to|want to|need to).*(delete|remove).*(equipment|machine)', 0.9),
                (r'delete my (equipment|machine)', 0.85),
            ],
            'cancel': [
                (r'^(cancel|stop|quit|exit|end|abort)$', 0.95),
                (r'(i want to|want to|let me).*(cancel|stop|quit|exit)', 0.9),
                (r'(don\'t want|not want).*(continue|proceed)', 0.85),
            ],
            'resume': [
                (r'^(resume|continue|proceed)$', 0.95),
                (r'(want to|let me).*(resume|continue)', 0.9),
            ],
            'restart': [
                (r'^(restart|start over|begin again)$', 0.95),
                (r'(want to|let me).*(restart|start over)', 0.9),
            ],
            'done': [
                (r'^(done|finished|complete|finish|next)$', 0.95),
                (r'(i am|i\'m).*(done|finished)', 0.9),
                (r'(that\'s all|all done|upload complete)', 0.85),
            ],
            'more': [
                (r'^(more|add more|upload more|additional)', 0.95),
                (r'(want to|need to).*(add more|upload more)', 0.9),
                (r'(more images|more photos|additional images)', 0.85),
                (r'(upload|add).*(more|additional)', 0.8),
            ],
            'help': [
                (r'^(help|what|how)$', 0.95),
                (r'(what can you|what do you|how do you)', 0.9),
                (r'(i don\'t understand|confused|explain)', 0.85),
            ]
        }
        max_confidence = 0
        detected_intent = None
        for intent, patterns in intent_patterns.items():
            for pattern, confidence in patterns:
                if re.search(pattern, message):
                    if confidence > max_confidence:
                        max_confidence = confidence
                        detected_intent = intent
        return detected_intent, max_confidence

    @staticmethod
    def extract_equipment_details(message):
        """Extract equipment name, brand, model from natural language"""
        message = message.lower()
        brands = ['caterpillar', 'cat', 'jcb', 'komatsu', 'volvo', 'hitachi', 'liebherr', 'terex', 'case', 'john deere', 'bobcat']
        equipment_types = ['excavator', 'bulldozer', 'crane', 'loader', 'mixer', 'dumper', 'roller', 'grader']
        extracted = {}
        for brand in brands:
            if brand in message:
                extracted['brand'] = brand.upper() if brand == 'cat' else brand.title()
                break
        for eq_type in equipment_types:
            if eq_type in message:
                extracted['type'] = eq_type.title()
                break
        model_match = re.search(r'\b([a-z]*\d+[a-z]*)\b', message)
        if model_match:
            extracted['model'] = model_match.group(1).upper()
        return extracted

    @staticmethod
    def normalize_condition(message):
        """Normalize condition input to standard values"""
        message = message.lower().strip()
        condition_mapping = {
            'new': ['new', 'brand new', 'unused', 'fresh', 'latest'],
            'used': ['used', 'old', 'worn', 'second hand', 'pre owned', 'fair', 'needs work', 'poor']
        }
        for standard, variations in condition_mapping.items():
            for variation in variations:
                if variation in message:
                    return standard.capitalize()
        for standard, variations in condition_mapping.items():
            for variation in variations:
                if NLPProcessor.similarity_ratio(message, variation) > 0.8:
                    return standard.capitalize()
        return None

    @staticmethod
    def extract_price(message):
        """Extract price from natural language"""
        message = message.lower().replace(',', '').replace('₹', '').replace('rs', '').replace('rupees', '')
        number_words = {
            'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
            'thousand': 1000, 'lakh': 100000, 'lakhs': 100000,
            'k': 1000, '1k': 1000, '2k': 2000, '5k': 5000, '10k': 10000
        }
        for word, value in number_words.items():
            if word in message:
                message = message.replace(word, str(value))
        price_match = re.search(r'(\d+(?:\.\d+)?)', message)
        if price_match:
            return float(price_match.group(1))
        return None

    @staticmethod
    def extract_date(message):
        """Extract and normalize date from various formats"""
        message = message.strip()
        date_formats = [
            '%d-%m-%Y', '%d/%m/%Y', '%d.%m.%Y',
            '%Y-%m-%d', '%Y/%m/%d', '%Y.%m.%d',
            '%d-%m-%y', '%d/%m/%y', '%d.%m.%y'
        ]
        for fmt in date_formats:
            try:
                parsed_date = datetime.datetime.strptime(message, fmt).date()
                return parsed_date.isoformat()
            except ValueError:
                continue
        if 'yesterday' in message.lower():
            return (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
        elif 'today' in message.lower():
            return datetime.date.today().isoformat()
        elif 'last month' in message.lower():
            last_month = datetime.date.today().replace(day=1) - datetime.timedelta(days=1)
            return last_month.isoformat()
        return None

    @staticmethod
    def parse_rent_preference(message):
        """Parse rent preference from natural language"""
        message = message.lower()
        rent_keywords = ['rent', 'rental', 'lease', 'hire', 'rent out', 'for rent', 'yes', 'y', 'ok', 'sure']
        is_for_rent = any(keyword in message for keyword in rent_keywords)
        return is_for_rent

def process_chatbot_message(request, message):
    if 'chat_state' not in request.session:
        request.session['chat_state'] = 'start'
        request.session['equipment_data'] = {}
    state = request.session['chat_state']
    data = request.session['equipment_data']
    original_message = message.strip()
    message = message.strip().lower()
    intent, confidence = NLPProcessor.extract_intent_and_confidence(original_message)

    if message == 'check_session':
        if state != 'start' and state != 'ask_name':
            return JsonResponse({'response': '', 'has_ongoing_session': True})
        return JsonResponse({'response': '', 'has_ongoing_session': False})

    if message == 'check_ongoing':
        has_ongoing = state not in ['start', 'ask_name']
        return JsonResponse({'has_ongoing_process': has_ongoing})

    if intent == 'cancel' and confidence > 0.8 or message == 'cancel_process':
        return handle_cancel(request)

    if intent == 'resume' and confidence > 0.8:
        if state != 'start' and state != 'ask_name':
            return get_resume_message(state, data)
        return JsonResponse({'response': 'No process to resume. Say "add equipment" to start a new registration.'})

    if intent == 'restart' and confidence > 0.8:
        request.session['chat_state'] = 'start'
        request.session['equipment_data'] = {}
        return JsonResponse({'response': 'Process restarted. Say "add equipment", "register machine", or "upload equipment" to begin.'})

    # Handle delete equipment intent
    if intent == 'delete_equipment' and confidence > 0.8:
        request.session['chat_state'] = 'display_seller_equipment' # New state to display equipment
        request.session['equipment_data'] = {} # Clear any ongoing registration
        return display_seller_equipment(request) # Call new function to display equipment

    if state == 'start':
        if intent == 'add_equipment' and confidence > 0.7:
            request.session['chat_state'] = 'ask_name'
            return JsonResponse({
                'response': (
                    'Great! I can help you register your equipment. You have two options:\n'
                    '📝 Quick Form: Go to Dashboard → Add Equipment\n'
                    '💬 Chat with me: I\'ll guide you step by step\n\n'
                    'Shall we begin the chat process? (Type "yes" or "start")\n'
                    '(You can type "cancel" anytime to stop)'
                )
            })
        elif intent == 'add_equipment' and confidence > 0.4:
            return JsonResponse({'response': 'It sounds like you want to add equipment! Try saying "add equipment", "register machine", or "upload equipment" to get started.'})
        elif intent == 'help':
            return JsonResponse({'response': 'I can help you register construction equipment for rent or sale. Just say:\n• "add equipment"\n• "register machine"\n• "upload equipment"\n• "delete equipment"\n\nWhat would you like to do?'})
        else:
            return JsonResponse({'response': 'I\'m here to help you register equipment for rent or sale. Try saying:\n• "add equipment"\n• "register my machine"\n• "I want to upload equipment"\n• "delete equipment"'})

    if state == 'ask_name':
        if message in ['yes', 'y', 'ok', 'sure', 'start', 'begin', 'proceed']:
            request.session['chat_state'] = 'name'
            return JsonResponse({'response': '🏗️ What is the Equipment Name?\n(e.g., "JCB Excavator", "Concrete Mixer", "Hydraulic Crane")\n\n(Type "cancel" to stop)'})
        elif intent == 'cancel':
            request.session['chat_state'] = 'start'
            request.session['equipment_data'] = {}
            return JsonResponse({'response': 'No problem! Come back when you\'re ready to register your equipment.'})
        else:
            return JsonResponse({'response': 'Would you like to start the equipment registration process? Please type "yes" to continue or "cancel" to stop.'})

    elif state == 'name':
        extracted_details = NLPProcessor.extract_equipment_details(original_message)
        data['name'] = original_message
        if 'brand' in extracted_details:
            data['suggested_brand'] = extracted_details['brand']
        if 'model' in extracted_details:
            data['suggested_model'] = extracted_details['model']
        request.session['chat_state'] = 'brand'
        response = f'✅ Equipment Name: {original_message}\n\n🏭 What\'s the Brand/Manufacturer?'
        if 'suggested_brand' in data:
            response += f'\n(I detected "{data["suggested_brand"]}" - just type "yes" to confirm or enter a different brand)'
        response += '\n\n(Type "cancel" to stop)'
        return JsonResponse({'response': response})

    elif state == 'brand':
        if message in ['yes', 'y', 'correct', 'right'] and 'suggested_brand' in data:
            data['brand'] = data['suggested_brand']
            del data['suggested_brand']
        else:
            data['brand'] = original_message
        request.session['chat_state'] = 'model'
        response = f'✅ Brand: {data["brand"]}\n\n🔧 What\'s the Model?'
        if 'suggested_model' in data:
            response += f'\n(I detected "{data["suggested_model"]}" - type "yes" to confirm or enter a different model)'
        response += '\n\n(Type "cancel" to stop)'
        return JsonResponse({'response': response})

    elif state == 'model':
        if message in ['yes', 'y', 'correct', 'right'] and 'suggested_model' in data:
            data['model'] = data['suggested_model']
            del data['suggested_model']
        else:
            data['model'] = original_message
        request.session['chat_state'] = 'condition'
        return JsonResponse({'response': f'✅ Model: {data["model"]}\n\n⚙️ What\'s the Condition?\n• New (brand new, unused)\n• Used (shows wear, may need some work)\n\n(Type "cancel" to stop)'})

    elif state == 'condition':
        normalized_condition = NLPProcessor.normalize_condition(original_message)
        if normalized_condition:
            data['condition'] = normalized_condition
            request.session['chat_state'] = 'description'
            return JsonResponse({'response': f'✅ Condition: {normalized_condition}\n\n📝 Please add a Description:\n(Describe the equipment, its features, usage, etc.)\n\n(Type "cancel" to stop)'})
        else:
            return JsonResponse({'response': 'Please specify the condition as:\n• "New" - brand new, unused\n• "Used" - shows wear, may need work\n\n(Type "cancel" to stop)'})

    elif state == 'description':
        data['description'] = original_message
        request.session['chat_state'] = 'rent_price'
        return JsonResponse({'response': f'✅ Description added\n\n💵 What\'s the Rent Price Per Day?\n(e.g., "5000", "₹5000", "five thousand")\n\n(Type "cancel" to stop)'})

    elif state == 'rent_price':
        price = NLPProcessor.extract_price(original_message)
        if price is not None and price > 0:
            data['rent_price_per_day'] = price
            data['is_for_rent'] = True
            request.session['chat_state'] = 'ownership_proof'
            return JsonResponse({'response': f'✅ Rent Price: ₹{price}/day\n\n📄 Please Upload Ownership Proof\n(PDF or Image file - invoice, receipt, registration, etc.)\n\n(Type "cancel" to stop)'})
        else:
            return JsonResponse({'response': 'Please enter a valid price amount:\n• Numbers: "5000"\n• With currency: "₹5000"\n• Written: "five thousand"\n\n(Type "cancel" to stop)'})

    elif state == 'ownership_proof':
        return JsonResponse({'response': '📄 Waiting for ownership proof upload...\n\nPlease use the file upload button above to select your document.\nIf you don\'t see the upload button, try refreshing the page.\n\n💡 Accepted formats: PDF, JPG, PNG\n\n(Type "cancel" to stop)'})

    elif state == 'equipment_images':
        if intent == 'done' and confidence > 0.8:
            if not data.get('equipment_images') or len(data.get('equipment_images', [])) == 0:
                return JsonResponse({'response': '📸 Please upload at least one equipment image before proceeding.\n\nUse the file upload button above to select photos.\n\n(Type "cancel" to stop)'})
            request.session['chat_state'] = 'confirmation'
            return create_confirmation_message(data)
        elif intent == 'more' and confidence > 0.8 or message in ['more', 'add more', 'upload more', 'additional']:
            image_count = len(data.get('equipment_images', []))
            return JsonResponse({
                'response': f'📸 You currently have {image_count} image(s) uploaded.\n\nSelect more images using the file dialog above to upload additional photos.\n\n(Type "done" when finished or "cancel" to stop)',
                'trigger_upload': True
            })
        else:
            image_count = len(data.get('equipment_images', []))
            if image_count > 0:
                return JsonResponse({'response': f'📸 You have uploaded {image_count} image(s).\n\n• Type "more" to upload additional images\n• Type "done" to proceed\n• Type "cancel" to stop'})
            else:
                return JsonResponse({'response': '📸 Please upload equipment images using the file upload button above.\n\nYou can select multiple images at once.\nIf the upload button doesn\'t appear, try refreshing the page.\n\n(Type "cancel" to stop)'})

    elif state == 'confirmation':
        if message in ['yes', 'y', 'confirm', 'submit', 'ok', 'sure']:
            return save_equipment(request, data)
        else:
            request.session['chat_state'] = 'start'
            request.session['equipment_data'] = {}
            return JsonResponse({'response': '❌ Submission cancelled. All data has been cleared.\n\nSay "add equipment" to start a new registration.'})

    # New states for deletion flow
    elif state == 'display_seller_equipment':
        # This state is primarily for displaying the list. The user's next message will be the code.
        # We just need to ensure the state transitions correctly.
        # The actual display logic is in the `display_seller_equipment` function called earlier.
        # If the user types something here, it's assumed to be the equipment code.
        return ask_equipment_code_to_delete(request, original_message) # Pass the message to the next step

    elif state == 'ask_equipment_code_to_delete':
        equipment_code = original_message.upper().strip()
        if not re.match(r'^EQ\d{4}$', equipment_code):
            return JsonResponse({'response': 'Invalid Equipment Code format. Please enter a code like "EQ0001".\n\n(Type "cancel" to stop)'})

        seller_id = request.session.get('seller_id')
        if not seller_id:
            return JsonResponse({'response': '❌ Session expired. Please log in again.'})

        try:
            equipment = Equipment.objects.get(equipment_code=equipment_code, seller_id=seller_id)
            if not equipment.is_approved:
                return JsonResponse({'response': f'Equipment "{equipment_code}" is not yet approved or cannot be deleted. Only approved equipment can be deleted via this chat.'})

            request.session['equipment_data']['equipment_to_delete_code'] = equipment_code
            request.session['chat_state'] = 'confirm_delete_equipment'
            return JsonResponse({
                'response': f'Are you sure you want to delete the following equipment?\n\n'
                            f'**Name:** {equipment.name}\n'
                            f'**Brand:** {equipment.brand}\n'
                            f'**Model:** {equipment.model}\n'
                            f'**Code:** {equipment.equipment_code}\n\n'
                            f'Type "yes" to confirm deletion or "no" to cancel.'
            })
        except Equipment.DoesNotExist:
            return JsonResponse({'response': f'Equipment with code "{equipment_code}" not found or you do not have permission to delete it.\n\n(Type "cancel" to stop)'})

    elif state == 'confirm_delete_equipment':
        if message in ['no', 'n']:
            request.session['chat_state'] = 'start'
            request.session['equipment_data'] = {}
            return JsonResponse({'response': 'Deletion cancelled. No equipment was removed.'})
        elif message in ['yes', 'y', 'confirm']:
            equipment_code = data.get('equipment_to_delete_code')
            if not equipment_code:
                return JsonResponse({'response': 'Error: Equipment code not found in session. Please restart the deletion process.'})

            return delete_equipment_from_db(request, equipment_code)
        else:
            return JsonResponse({'response': 'Please confirm by typing "yes" or "no".'})

    return JsonResponse({'response': 'I didn\'t understand that. Type "help" for assistance or "cancel" to stop the current process.'})

def handle_cancel(request):
    request.session['chat_state'] = 'start'
    request.session['equipment_data'] = {}
    return JsonResponse({'response': '❌ Process cancelled. All data has been cleared.\n\nSay "add equipment", "register machine", "upload equipment", or "delete equipment" to start fresh.'})

def create_confirmation_message(data):
    message = "📋 **Equipment Registration Summary**\n\n"
    message += f"🏗️ **Name:** {data.get('name', 'N/A')}\n"
    message += f"🏭 **Brand:** {data.get('brand', 'N/A')}\n"
    message += f"🔧 **Model:** {data.get('model', 'N/A')}\n"
    message += f"⚙️ **Condition:** {data.get('condition', 'N/A')}\n"
    message += f"📝 **Description:** {data.get('description', 'N/A')}\n"
    message += f"💰 **Rent Price Per Day:** ₹{data.get('rent_price_per_day', 0)}\n"
    image_count = len(data.get('equipment_images', []))
    message += f"📸 **Images:** {image_count} uploaded\n"
    message += f"📄 **Ownership Proof:** Uploaded\n\n"
    message += "✅ **Confirm submission?** (Type 'yes' to submit or 'no' to cancel)\n\n"
    message += "(Type 'cancel' to stop)"
    return JsonResponse({'response': message})

def save_equipment(request, data):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return JsonResponse({'response': '❌ Session expired. Please log in again.'})
    try:
        seller = Seller.objects.get(id=seller_id)
        equipment = Equipment(
            seller=seller,
            name=data['name'],
            brand=data['brand'],
            model=data['model'],
            condition=data['condition'],
            description=data['description'],
            is_for_rent=True,
            rent_price_per_day=data.get('rent_price_per_day'),
            ownership_proof=data.get('ownership_proof'),
            is_approved=False
        )
        equipment.save()
        for img_path in data.get('equipment_images', []):
            EquipmentImage.objects.create(equipment=equipment, image=img_path)
        
        # # Send email to admin for approval
        # subject = 'New Equipment Submitted for Approval'
        # admin_email = 'krishirent80@gmail.com' # Replace with your admin email
        # context = {
        #     'seller': seller,
        #     'equipment': equipment,
        # }
        # message = render_to_string('seller/request.html', context)
        # send_mail(
        #     subject,
        #     '', # plain text message optional
        #     settings.DEFAULT_FROM_EMAIL,
        #     [admin_email],
        #     html_message=message
        # )

        request.session['chat_state'] = 'start'
        request.session['equipment_data'] = {}
        return JsonResponse({'response': '🎉 **Success!** Your equipment has been submitted for approval.\n\n📧 You\'ll receive an email notification once it\'s reviewed.\n📱 Check your dashboard for status updates.\n\n💡 Want to add more equipment? Just say "add equipment"!'})
    except Exception as e:
        return JsonResponse({'response': f'❌ Error saving equipment: {str(e)}\n\nPlease try again or contact support.'})

def delete_equipment_from_db(request, equipment_code):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return JsonResponse({'response': '❌ Session expired. Please log in again.'})

    try:
        equipment = Equipment.objects.get(equipment_code=equipment_code, seller_id=seller_id)
        
        # Ensure only approved equipment can be deleted via this flow
        if not equipment.is_approved:
            return JsonResponse({'response': f'Equipment "{equipment_code}" is not yet approved or cannot be deleted. Only approved equipment can be deleted via this chat.'})

        equipment_name = equipment.name # Store name before deletion

        # Delete ownership proof file
        if equipment.ownership_proof:
            file_path = os.path.join(settings.MEDIA_ROOT, equipment.ownership_proof.name)
            if os.path.exists(file_path):
                os.remove(file_path)
                # print(f"Deleted ownership proof file: {file_path}") # For debugging
            # else:
                # print(f"Ownership proof file not found: {file_path}") # For debugging

        # Delete associated equipment image files
        for img in equipment.images.all():
            if img.image:
                file_path = os.path.join(settings.MEDIA_ROOT, img.image.name)
                if os.path.exists(file_path):
                    os.remove(file_path)
                    # print(f"Deleted equipment image file: {file_path}") # For debugging
                # else:
                    # print(f"Equipment image file not found: {file_path}") # For debugging
        
        # Now delete the equipment object, which will cascade delete EquipmentImage records
        equipment.delete()
        
        request.session['chat_state'] = 'start'
        request.session['equipment_data'] = {}
        return JsonResponse({'response': f'✅ Equipment "{equipment_name}" (Code: {equipment_code}) and all its associated files have been successfully deleted.'})
    except Equipment.DoesNotExist:
        return JsonResponse({'response': f'Error: Equipment with code "{equipment_code}" not found or you do not have permission to delete it.'})
    except Exception as e:
        return JsonResponse({'response': f'❌ An error occurred during deletion: {str(e)}. Please try again.'})

def display_seller_equipment(request):
    seller_id = request.session.get('seller_id')
    if not seller_id:
        return JsonResponse({'response': '❌ Session expired. Please log in again.'})

    try:
        seller_equipment = Equipment.objects.filter(seller_id=seller_id, is_approved=True).order_by('equipment_code')
        if not seller_equipment.exists():
            request.session['chat_state'] = 'start' # Reset state if no equipment
            return JsonResponse({'response': 'You currently have no approved equipment listed. Nothing to delete.'})

        message = "📋 **Your Approved Equipment:**\n\n"
        for eq in seller_equipment:
            message += f"• **Code:** {eq.equipment_code}\n"
            message += f"  **Name:** {eq.name}\n"
            message += f"  **Brand:** {eq.brand}\n"
            message += f"  **Model:** {eq.model}\n"
            message += f"  **Condition:** {eq.condition}\n"
            message += f"  **Rent Price:** ₹{eq.rent_price_per_day or 'N/A'}/day\n\n"
        
        message += "Please enter the **Equipment Code** of the item you wish to delete (e.g., 'EQ0001').\n\n(Type 'cancel' to stop)"
        
        request.session['chat_state'] = 'ask_equipment_code_to_delete' # Transition to next state
        return JsonResponse({'response': message})

    except Exception as e:
        request.session['chat_state'] = 'start'
        request.session['equipment_data'] = {}
        return JsonResponse({'response': f'❌ Error fetching your equipment: {str(e)}. Please try again.'})

def get_resume_message(state, data):
    base_data = ""
    if data.get('name'):
        base_data += f"Equipment: {data['name']}"
    if data.get('brand'):
        base_data += f", Brand: {data['brand']}"
    if data.get('model'):
        base_data += f", Model: {data['model']}"
    if base_data:
        base_data = f"\n\n📋 **Current data:** {base_data}"
    resume_messages = {
        'name': 'Resuming equipment registration...\n\n🏗️ What is the Equipment Name?' + base_data,
        'brand': f'Resuming equipment registration...{base_data}\n\n🏭 What\'s the Brand/Manufacturer?',
        'model': f'Resuming equipment registration...{base_data}\n\n🔧 What\'s the Model?',
        'condition': f'Resuming equipment registration...{base_data}\n\n⚙️ What\'s the Condition? (New/Used)',
        'description': f'Resuming equipment registration...{base_data}\n\n📝 Please add a Description:',
        'rent_price': f'Resuming equipment registration...{base_data}\n\n💵 What\'s the Rent Price Per Day?',
        'ownership_proof': f'Resuming equipment registration...{base_data}\n\n📄 Please Upload Ownership Proof',
        'equipment_images': f'Resuming equipment registration...{base_data}\n\n📸 Upload equipment images or type "done" to proceed',
        'confirmation': f'Resuming equipment registration...{base_data}\n\n✅ Ready to submit? (yes/no)',
        'display_seller_equipment': 'Resuming equipment deletion...\n\n📋 Here is your approved equipment list. Please provide the Equipment Code to delete (e.g., "EQ0001").',
        'ask_equipment_code_to_delete': 'Resuming equipment deletion...\n\n🗑️ Please provide the Equipment Code to delete (e.g., "EQ0001").',
        'confirm_delete_equipment': 'Resuming equipment deletion...\n\nAre you sure you want to delete this equipment? Type "yes" to confirm or "no" to cancel.'
    }
    message = resume_messages.get(state, 'Resuming from the beginning. Say "add equipment" to start.')
    return JsonResponse({'response': message})
