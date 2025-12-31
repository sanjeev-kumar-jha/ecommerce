from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.csrf import csrf_exempt  # ✅ Missing import fixed
from django.http import HttpResponseBadRequest  # ✅ Missing import fixed
from django.conf import settings
import razorpay


import razorpay

from .models import Product, Order, OrderItem  # ✅ Import Order & OrderItem

# Razorpay client setup
razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))


def product_list(request):
    products = Product.objects.all()
    return render(request, 'shop/product_list.html', {'products': products})


def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    return render(request, 'shop/product_detail.html', {'product': product})


def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart = request.session.get('cart', {})

    if str(product_id) in cart:
        cart[str(product_id)]['quantity'] += 1
    else:
        cart[str(product_id)] = {
            'name': product.name,
            'price': float(product.price),
            'quantity': 1,
            'image': product.image.url,
        }

    request.session['cart'] = cart
    return redirect('product_list')


def view_cart(request):
    cart = request.session.get('cart', {})
    return render(request, 'shop/cart.html', {'cart': cart})


def clear_cart(request):
    request.session['cart'] = {}
    return redirect('product_list')


@csrf_exempt
def checkout(request):
    cart = request.session.get('cart', {})
    grand_total = sum(item['price'] * item['quantity'] for item in cart.values())

    if not cart:
        return redirect('view_cart')

    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        mobile = request.POST.get('mobile')

        razorpay_payment_id = request.POST.get('razorpay_payment_id')
        razorpay_order_id = request.POST.get('razorpay_order_id')
        razorpay_signature = request.POST.get('razorpay_signature')

        if not (razorpay_payment_id and razorpay_order_id and razorpay_signature):
            return HttpResponseBadRequest("Payment verification data missing.")

        params_dict = {
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': razorpay_payment_id,
            'razorpay_signature': razorpay_signature,
        }

        try:
            razorpay_client.utility.verify_payment_signature(params_dict)
        except razorpay.errors.SignatureVerificationError:
            return HttpResponseBadRequest("Payment Signature verification failed.")

        order = Order.objects.create(
            customer_name=name,
            customer_email=email,
            customer_mobile=mobile,
            total_amount=grand_total
        )

        for item in cart.values():
            OrderItem.objects.create(
                order=order,
                product_name=item['name'],
                price=item['price'],
                quantity=item['quantity']
            )

        request.session['cart'] = {}  # ✅ Clear cart after order
        return render(request, 'shop/order_success.html', {'order': order})

    else:
        DATA = {
            "amount": int(grand_total * 100),  # Razorpay needs amount in paise
            "currency": "INR",
            "payment_capture": 1,
        }
        payment = razorpay_client.order.create(data=DATA)

        return render(request, 'shop/checkout.html', {
            'cart': cart,
            'grand_total': grand_total,
            'razorpay_key': settings.RAZORPAY_KEY_ID,
            'payment': payment,
        })
razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))