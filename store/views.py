from .models import *
from django.http import JsonResponse
import datetime
from .utils import cartData, guestOrder
from django.contrib.auth.models import Group
from .models import Product, Token
from django.shortcuts import render, redirect
from django.utils import timezone
import json

# View for the user's profile page
def profile(request):
    # Retrieve cart data for the user
    Data = cartData(request)
    cartItems = Data['cartItems']

    user = request.user
    owner = Group.objects.get(name='Owner')

    # Check if the user is an owner or superuser, and redirect accordingly
    if user.is_superuser or (owner in user.groups.all()):
        return redirect('Auth_site')
    else:
        staff_group = Group.objects.get(name='Staff')

        # Check if the user is a staff member and redirect to the admin page
        if staff_group in user.groups.all():
            return redirect('/admin/')
    
    try:
        # Try to get the customer associated with the user
        customer = Customer.objects.get(user=user)
        orders = Order.objects.filter(customer=customer)
    except:
        # Handle the case where the customer doesn't exist yet
        customer = Customer.objects.get(user=user)
        orders = []

    # Update user and customer information if provided in a POST request
    if request.POST.get('first_name') != None or request.POST.get('last_name') != None or request.POST.get('email')!= None:
        customer = Customer.objects.get(user=user)
        customer.name = request.POST.get('first_name') + " " + request.POST.get('last_name')
        customer.email = request.POST.get('email')
        customer.phone_number = request.POST.get('phone_number')
        customer.save()
        user.first_name = request.POST.get('first_name')
        user.last_name = request.POST.get('last_name')
        user.email = request.POST.get('email')
        user.save()

    # Prepare context data and render the profile page
    context = {'orders': orders, 'user': user, 'cartItems': cartItems, 'customer': customer}
    respond = render(request, 'store/profile.html', context)
    return respond

# View for the store page
def store(request):
    Data = cartData(request)
    cartItems = Data['cartItems']
    products = Product.objects.all()
    categories = Category.objects.all()

    context = {"products": products, 'cartItems': cartItems, 'categories': categories}

    respond = render(request, 'store/store.html', context)

    return respond

# View for searching products
def search_products(request):
    Data = cartData(request)
    search_query = request.GET.get('search')

    products = Product.objects.filter(name__startswith=search_query)
    categories = Category.objects.all()
    cartItems = Data['cartItems']

    context = {'products': products, 'cartItems': cartItems, 'categories': categories}

    respond = render(request, 'store/store.html', context)

    return respond

# View for displaying products within a category
def categories(request, category_name):
    Data = cartData(request)
    products = Product.objects.filter(category__name__startswith=category_name)
    categories = Category.objects.all()
    cartItems = Data['cartItems']

    context = {'products': products, 'cartItems': cartItems, 'categories': categories}

    respond = render(request, 'store/store.html', context)

    return respond

# View for displaying products within a subcategory
def subcategories(request, category_name, subcategory_name):
    Data = cartData(request)

    products = Product.objects.filter(subcategory__name__startswith=subcategory_name)
    categories = Category.objects.all()

    cartItems = Data['cartItems']

    context = {'products': products, 'cartItems': cartItems, 'categories': categories}

    respond = render(request, 'store/store.html', context)

    return respond

# View for displaying details of a single product
def view_product(request, product_id):
    Data = cartData(request)

    cartItems = Data['cartItems']
    product = Product.objects.get(id=product_id)

    context = {'product': product, 'cartItems': cartItems}

    respond = render(request, 'store/view.html', context)

    return respond

# View for the contact page
def contact(request):
    Data = cartData(request)
    cartItems = Data['cartItems']

    context = {'cartItems': cartItems}

    respond = render(request, 'store/contact.html', context)

    return respond

# View for the shopping cart page
def cart(request):
    Data = cartData(request)

    items = Data['items']
    order = Data['order']
    cartItems = Data['cartItems']

    context = {"items": items, "order": order, 'cartItems': cartItems}

    respond = render(request, 'store/cart.html', context)

    return respond

# View for updating items in the cart
def updateItem(request):
    data = json.loads(request.body)
    productId = data['productId']
    action = data['action']

    customer = request.user.customer
    product = Product.objects.get(id=productId)
    order, created = Order.objects.get_or_create(customer=customer, payment_complete=False)
    orderItem, created = OrderItem.objects.get_or_create(order=order, product=product)
    
    if action == 'add' and orderItem.quantity < product.max_quantity:
        orderItem.quantity = orderItem.quantity + 1
    elif action == 'remove':
        orderItem.quantity = orderItem.quantity - 1
    orderItem.save()

    if orderItem.quantity <= 0:
        orderItem.delete()

    return JsonResponse('Item was added', safe=False)

# View for the checkout page
def checkout(request):
    Data = cartData(request)

    items = Data['items']
    order = Data['order']
    cartItems = Data['cartItems']

    context = {"items": items, "order": order, 'cartItems': cartItems, 'customer_phone_number': Data['customer_phone_number']}

    respond = render(request, 'store/checkout.html', context)

    return respond

# View for processing an order
def processOrder(request):
    transaction_id = datetime.datetime.now().timestamp()
    data = json.loads(request.body)
    
    if request.user.is_authenticated:
        customer = request.user.customer
        customer.phone_number = data['customer']
        order, created = Order.objects.get_or_create(customer=customer, payment_complete=False)
    else:
        customer, order = guestOrder(request, data)

    total = float(data['form']['total'])
    order.transaction_id = transaction_id

    if total == float(order.get_cart_total):
        order.payment_complete = True
    order.save()

    result = request.session['result']
    if result == 'True':
        for item in order.orderitem_set.all():
            product = Product.objects.get(id=item.product.id)
            product.max_quantity -= item.quantity
            product.save()

    ShippingAddress.objects.create(
        customer=customer,
        order=order,
        address=data['shipping']['address'],
        city=data['shipping']['city'],
        state=data['shipping']['state'],
        country=data['shipping']['country'],
        zipcode=data['shipping']['zipcode'],
    )

    return JsonResponse('Payment completed', safe=False)

# View for checking the quantity of items in the cart
def check_quantity(request):
    result = True
    trouble_items = []
    
    if request.method == 'POST':
        data = json.loads(request.body)

        if request.user.is_authenticated:
            customer = request.user.customer
            customer.phone_number = data['customer']
            order, created = Order.objects.get_or_create(customer=customer, payment_complete=False)
        else:
            customer, order = guestOrder(request, data)

        for item in order.orderitem_set.all():
            product = Product.objects.get(id=item.product.id)
            if item.quantity > product.max_quantity:
                result = False
                trouble_items.append(item.product.name)

        request.session['result'] = str(result)

    return JsonResponse({'result': result, 'trouble_items': trouble_items})

# View for the authentication site for owners and superusers
def Auth_site(request):
    user = request.user
    owner = Group.objects.get(name='Owner')

    if user.is_superuser or (owner in user.groups.all()):
        allegro_token, created = Token.objects.get_or_create(name="allegro")
        olx_token, created = Token.objects.get_or_create(name="olx")
        return render(request, 'store/authorization.html', {'allegro_authorized': allegro_token.authorized, 'olx_authorized': olx_token.authorized})
    else:
        return redirect('/')
