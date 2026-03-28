
def food_products_purchase(request):
    if not request.session.get('is_logged_in'):
        return redirect('login_request')

    q = request.GET.get('q', '')
    products = FoodProduct.objects.filter(is_approved=True)

    if q:
        products = products.filter(product_name__icontains=q)

    # Accept optional coordinates from GET params (do not store in session)
    user_lat = _to_float(request.GET.get('lat'))
    user_lng = _to_float(request.GET.get('lng'))

    if user_lat is not None and user_lng is not None:
        from math import radians, sin, cos, asin, sqrt

        def haversine(lat1, lon1, lat2, lon2):
            # Earth radius (km)
            R = 6371.0
            dlat = radians(lat2 - lat1)
            dlon = radians(lon2 - lon1)
            a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
            c = 2 * asin(sqrt(a))
            return R * c

        prod_list = []
        for prod in products:
            s_lat = getattr(prod.seller, 'latitude', None)
            s_lng = getattr(prod.seller, 'longitude', None)
            dist = None
            if s_lat is not None and s_lng is not None:
                try:
                    dist = haversine(user_lat, user_lng, float(s_lat), float(s_lng))
                except Exception:
                    dist = None
            # attach for template display
            prod.distance_km = dist
            prod_list.append(prod)

        # Sort: available distances first ascending, then those without distance
        prod_list.sort(key=lambda e: (e.distance_km is None, e.distance_km if e.distance_km is not None else float('inf')))
        products = prod_list

    # Determine buyer profile completeness for front-end notice
    email = request.session.get('user_email')
    buyer = Buyer.objects.filter(email=email).first() if email else None
    if buyer:
        profile_complete, missing_fields = is_buyer_profile_complete(buyer)
    else:
        # If not logged in, don't block via front-end (backend will enforce on action)
        profile_complete, missing_fields = True, []

    return render(request, 'farmer/food_products_purchase.html', {
        'products': products,
        'profile_complete': profile_complete,
        'missing_fields': missing_fields,
        'q': q,
    })
