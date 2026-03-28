
# -------------------- My Purchases View --------------------
def my_purchases(request):
    if not request.session.get('is_logged_in'):
        return redirect('login_request')
    
    buyer_email = request.session.get('user_email')
    buyer = get_object_or_404(Buyer, email=buyer_email)
    
    # Import locally to avoid circular dependency if placed at top with partial app load
    from holder.models import FoodPayment
    
    purchases = FoodPayment.objects.filter(buyer=buyer).order_by('-created_at').select_related('food_product', 'food_product__seller')
    
    return render(request, 'farmer/my_purchases.html', {
        'purchases': purchases,
        'buyer': buyer
    })
