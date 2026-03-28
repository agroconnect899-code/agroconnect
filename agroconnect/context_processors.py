from holder.models import Seller, SellerNotification
from manager.models import AdminNotification

def notification_counts(request):
    counts = {
        'seller_unread_count': 0,
        'admin_unread_count': 0,
    }

    # Seller Notifications
    seller_id = request.session.get('seller_id')
    if seller_id:
        try:
            seller = Seller.objects.get(id=seller_id)
            counts['seller_unread_count'] = SellerNotification.objects.filter(seller=seller, is_read=False).count()
        except Seller.DoesNotExist:
            pass

    # Admin Notifications
    if request.session.get('admin_id'):
        counts['admin_unread_count'] = AdminNotification.objects.filter(is_read=False).count()

    return counts
