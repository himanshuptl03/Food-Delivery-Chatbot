from datetime import timezone
from django.shortcuts import render, HttpResponse, redirect
from django.http import HttpResponseRedirect

# I have created this file - Darshan
# from django.http import HttpResponse
from .models import Product, Contact, Orders, OrderUpdate
from django.contrib.auth.models import User
from django.contrib import messages
from math import ceil
from django.contrib.auth import authenticate, login, logout
import json
from django.views.decorators.csrf import csrf_exempt
from PayTm import Checksum
MERCHANT_KEY = 'kbzk1DSbJiV_O3p5';   # Your-Merchant-Key-Here
from django.shortcuts import render
from .models import Orders, Product
import json

def index(request):
    allProds = []
    catprods = Product.objects.values('category', 'id')
    cats = {item['category'] for item in catprods}
    for cat in cats:
        prod = Product.objects.filter(category=cat)
        n = len(prod)
        nSlides = n // 4 + ceil((n / 4) - (n // 4))
        allProds.append([prod, range(1, nSlides), nSlides])
    darshan = {'allProds': allProds}
    return render(request, 'shop/index.html', darshan)
    # return HttpResponse("<h1 align='center'> <font color='#FF0000' size='9' > Welcome Our Restaurant </font> </h1>")


def about(request):
    return render(request, 'shop/about.html')


def contact(request):
    thank = False
    if request.method == "POST":
        name = request.POST.get('name', '')
        email = request.POST.get('email', '')
        phone = request.POST.get('phone', '')
        desc = request.POST.get('desc', '')
        contact = Contact(name=name, email=email, phone=phone, desc=desc)
        contact.save()
        thank = True
        return render(request, 'shop/contact.html', {'thank': thank})
    return render(request, 'shop/contact.html', {'thank': thank})


def tracker(request):
    if request.method == "POST":
        orderId = request.POST.get('orderId', '')
        email = request.POST.get('email', '')
        name = request.POST.get('name', '')
        password = request.POST.get('password')
        user = authenticate(username=name, password=password)
        if user is not None:
            try:
                order = Orders.objects.filter(order_id=orderId, email=email)
                if len(order) > 0:
                    update = OrderUpdate.objects.filter(order_id=orderId)
                    updates = []
                    for item in update:
                        updates.append({'text': item.update_desc, 'time': item.timestamp})
                        response = json.dumps({"status": "success", "updates": updates, "itemsJson": order[0].items_json}, default=str)
                    return HttpResponse(response)
                else:
                    return HttpResponse('{"status":"noitem"}')
            except Exception as e:
                return HttpResponse('{"status":"error"}')
        else:
            return HttpResponse('{"status":"Invalid"}')
    return render(request, 'shop/tracker.html')


def orderView(request):
    if request.user.is_authenticated:
        current_user = request.user
        orderHistory = Orders.objects.filter(userId=current_user.id)
        if len(orderHistory) == 0:
            messages.info(request, "You have not ordered.")
            return render(request, 'shop/orderView.html')
        return render(request, 'shop/orderView.html', {'orderHistory': orderHistory})
    return render(request, 'shop/orderView.html')


def searchMatch(query, item):
    if query in item.desc.lower() or query in item.product_name.lower() or query in item.category.lower() or query in item.desc or query in item.product_name or query in item.category or query in item.desc.upper() or query in item.product_name.upper() or query in item.category.upper():
        return True
    else:
        return False


def search(request):
    query = request.GET.get('search')
    allProds = []
    catprods = Product.objects.values('category', 'id')
    cats = {item['category'] for item in catprods}
    for cat in cats:
        prodtemp = Product.objects.filter(category=cat)
        prod = [item for item in prodtemp if searchMatch(query, item)]
        n = len(prod)
        nSlides = n // 4 + ceil((n / 4) - (n // 4))
        if len(prod) != 0:
            allProds.append([prod, range(1, nSlides), nSlides])
    darshan = {'allProds': allProds, "msg": ""}
    if len(allProds) == 0 or len(query) < 3:
        darshan = {'msg': "No item available. Please make sure to enter relevant search query"}
    return render(request, 'shop/search.html', darshan)


def checkout(request):
    if request.method == "POST":
        items_json = request.POST.get('itemsJson', '')
        user_id = request.POST.get('user_id', '')
        name = request.POST.get('name', '')
        amount = request.POST.get('amount', '')
        email = request.POST.get('email', '')
        address = request.POST.get('address1', '') + " " + request.POST.get('address2', '')
        city = request.POST.get('city', '')
        state = request.POST.get('state', '')
        zip_code = request.POST.get('zip_code', '')
        phone = request.POST.get('phone', '')
        order = Orders(items_json=items_json, userId=user_id, name=name, email=email, address=address, city=city, state=state, zip_code=zip_code, phone=phone, amount=amount)
        order.save()
        update = OrderUpdate(order_id=order.order_id, update_desc="The Order has been Placed")
        update.save()
        thank = True
        id = order.order_id
        if 'onlinePay' in request.POST:
            # Request paytm to transfer the amount to your account after payment by user
            darshan_dict = {

                'MID': 'WorldP64425807474247',  # Your-Merchant-Id-Here
                'ORDER_ID': str(order.order_id),
                'TXN_AMOUNT': str(amount),
                'CUST_ID': email,
                'INDUSTRY_TYPE_ID': 'Retail',
                'WEBSITE': 'WEBSTAGING',
                'CHANNEL_ID': 'WEB',
                'CALLBACK_URL': 'http://127.0.0.1:8000/shop/handlerequest/',

            }
            darshan_dict['CHECKSUMHASH'] = Checksum.generate_checksum(darshan_dict, MERCHANT_KEY)
            return render(request, 'shop/paytm.html', {'darshan_dict': darshan_dict})
        elif 'cashOnDelivery' in request.POST:
            return render(request, 'shop/checkout.html', {'thank': thank, 'id': id})
    return render(request, 'shop/checkout.html')


def productView(request, myid):
    product = Product.objects.filter(id=myid)
    # print(product)
    return render(request, 'shop/prodView.html', {'product': product[0]})


def handeLogin(request):
    if request.method == "POST":
        # Get the post parameters
        loginusername = request.POST['loginusername']
        loginpassword = request.POST['loginpassword']

        user = authenticate(username=loginusername, password=loginpassword)
        if user is not None:
            login(request, user)
            messages.success(request, "Successfully Logged In")
            return HttpResponseRedirect(request.META.get('HTTP_REFERER'))
        else:
            messages.warning(request, "Invalid credentials! Please try again")
            return HttpResponseRedirect(request.META.get('HTTP_REFERER'))

    return HttpResponse("404- Not found")


def handleSignUp(request):
    if request.method == "POST":
        # Get the post parameters
        username = request.POST['username']
        f_name = request.POST['f_name']
        l_name = request.POST['l_name']
        email = request.POST['email1']
        phone = request.POST['phone']
        password = request.POST['password']
        password1 = request.POST['password1']

        # check for errorneous input
        if (password1 != password):
            messages.warning(request, " Passwords do not match")
            return HttpResponseRedirect(request.META.get('HTTP_REFERER'))

        try:
            user = User.objects.get(username=username)
            messages.warning(request, " Username Already taken. Try with different Username.")
            return HttpResponseRedirect(request.META.get('HTTP_REFERER'))
        except User.DoesNotExist:
            # Create the user
            myuser = User.objects.create_user(username=username, email=email, password=password)
            myuser.first_name = f_name
            myuser.last_name = l_name
            myuser.phone = phone
            myuser.save()
            messages.success(request, " Your Account has been successfully created")
            return HttpResponseRedirect(request.META.get('HTTP_REFERER'))
    else:
        return HttpResponse("404 - Not found")


def handleLogout(request):
    logout(request)
    messages.success(request, "Successfully logged out")
    return HttpResponseRedirect(request.META.get('HTTP_REFERER'))


@csrf_exempt
def handlerequest(request):
    # paytm will send you post request here
    form = request.POST
    response_dict = {}
    for i in form.keys():
        response_dict[i] = form[i]
        if i == 'CHECKSUMHASH':
            checksum = form[i]

    verify = Checksum.verify_checksum(response_dict, MERCHANT_KEY, checksum)
    if verify:
        if response_dict['RESPCODE'] == '01':
            print('order successful')
        else:
            print('order was not successful because' + response_dict['RESPMSG'])
    return render(request, 'shop/paymentstatus.html', {'response': response_dict})

from django.shortcuts import render
from django.http import JsonResponse
from .models import Orders

# def chatbot_view(request):
#     if request.method == "POST":
#         user_message = request.POST.get("message")
#         response = chatbot_logic(user_message)
#         print(response)
#         return JsonResponse({"response": response})

#     return render(request, "shop/chat.html")
def chatbot_view(request):
    if request.method == "POST":
        user_message = request.POST.get("message")
        response = chatbot_logic(user_message, request)  # Pass the request
        return JsonResponse({"response": response})

    return render(request, "shop/chat.html")

# #working
# def chatbot_logic(user_message, request):
#     user_message = user_message.lower()
#     if user_message=='':        
#         return "Hello! Welcome to our food ordering chatbot service."
#     # Greet user and provide menu options
#     if "hello" in user_message or "hi" in user_message:
#         request.session['step'] = 'select_option'
#         return "Hello! Welcome to our food ordering chatbot service. Here is our select_options:\n1. Place Order \n2. Track Order. "
#         # return "Hello! Welcome to our food ordering chatbot service. Here is our menu:\n1. Pizza\n2. Burger\n3. Pasta\nPlease type the item number to order."

#     # If user is selecting an item
#     if request.session.get('step') == 'select_option':
#         if user_message in ["1", "2"]:
#             items = {"1": "Place order", "2": "Track_order"}
#             # items = {"1":{name:"Place order",value:'select_item'} , "2":{name:"Track order",value:'Track_order'} }
#             request.session['step'] = items[user_message]
#             print("slecte options=>",request.session['step'] )
#             return f"You selected {items[user_message]}.Here is our menu:\n1. Pizza\n2. Burger\n3. Pasta\nPlease type the item number to order."
#         return "Please select a valid item number (1, 2, or 3)."

#     # If user is selecting an item
#     if request.session.get('step') == 'Place order':
#         if user_message in ["1", "2", "3"]:
#             items = {"1": "Pizza", "2": "Burger", "3": "Pasta"} #select from database table as key value 
#             request.session['selected_item'] = items[user_message]
#             request.session['step'] = 'select_quantity'
#             return f"You selected {items[user_message]}. Please specify the quantity (e.g., '2')."
#         return "Please select a valid item number (1, 2, or 3)."
#     # If user is selecting an item
#     if request.session.get('step') == 'Track_order':
#         if user_message in ["1", "2", "3"]:

#             # items = {"1": "Pizza", "2": "Burger", "3": "Pasta"}
#             # request.session['selected_item'] = items[user_message]
#             # request.session['step'] = 'select_quantity'
#             return f"Your order details is. {items[user_message]}."
#         return "Please select a valid item number (1, 2, or 3)."

#     # If user is specifying the quantity
#     if request.session.get('step') == 'select_quantity':
#         if user_message.isdigit() and int(user_message) > 0:
#             selected_item = request.session.get('selected_item')
#             quantity = int(user_message)
#             # Store the order in the database
#             # Assume amount is calculated based on quantity, here just for illustration
#             amount = 100 * quantity  # Assuming each item costs 100 (adjust as necessary)

#             # Prepare items data to store as JSON (you can add more complex structures if needed)
#             items_dict = {
#                 'food_item': selected_item,
#                 'quantity': quantity
#             }

#             # Convert the dictionary to a JSON string to store in items_json
#             items_json = json.dumps(items_dict)

#             # Store the order in the database
#             order = Orders.objects.create(
#                 name="Guest",  # Or you can replace this with an actual name if available
#                 email="",  # Optionally set an email if available
#                 address="Sample Address",  # You can replace this with a real address
#                 city="Sample City",  # Example city
#                 state="Sample State",  # Example state
#                 zip_code="123456",  # Example zip code
#                 phone= "1234567890",  # Example phone number
#                 amount=amount,  # The calculated amount
#                 items_json=items_json,  # Store the selected item and quantity as JSON
#                 userId=0,  # Set to 0 if the user is not logged in, otherwise use the logged-in user's ID
#             )
#             request.session.flush()  # Clear session data after order completion
#             return f"Your order for {quantity} {selected_item}(s) has been placed! Your order number is {order.order_id}. Thank you!"

#         return "Please enter a valid quantity greater than 0."

#     return "I didn't understand that. Please start by saying 'Hello'."

# code to resue
# def chatbot_logic(user_message, request):
#     user_message = user_message.lower()

#     if user_message == '':
#         return "Hello! Welcome to our food ordering chatbot service."

#     # Greet user and provide menu options
#     if "hello" in user_message or "hi" in user_message:
#         request.session['step'] = 'select_option'
#         return "Hello! Welcome to our food ordering chatbot service. Here is our select_options:\n1. Place Order \n2. Track Order."

#     # If user is selecting an option (Place order or Track order)
#     if request.session.get('step') == 'select_option':
#         if user_message in ["1", "2"]:
#             items = {"1": "Place order", "2": "Track order"}
#             request.session['step'] = items[user_message]
#             return f"You selected {items[user_message]}." 
#             # Here is our menu of available products:\n" + get_product_menu()
#         return "Please select a valid item number (1, 2)."

#     # If user is selecting an item to place an order
#     if request.session.get('step') == 'Place order':
#         if user_message.isdigit() and int(user_message) in range(1, len(Product.objects.all()) + 1):
#             selected_product = get_product_by_index(int(user_message) - 1)  # Fetch product based on index
#             request.session['selected_item'] = selected_product.product_name
#             request.session['step'] = 'select_quantity'
#             return f"You selected {selected_product.product_name}. Please specify the quantity (e.g., '2')."
#         return f"Please select a valid item number (1, {len(Product.objects.all())})."

#     # If user is specifying the quantity
#     if request.session.get('step') == 'select_quantity':
#         if user_message.isdigit() and int(user_message) > 0:
#             selected_item = request.session.get('selected_item')
#             quantity = int(user_message)
            
            # # Fetch the price of the selected item
            # selected_product = Product.objects.get(product_name=selected_item)
            # amount = selected_product.price * quantity  # Calculate amount based on quantity

            # # Prepare items data to store as JSON (food item and quantity)
            # items_dict = {
            #     'food_item': selected_item,
            #     'quantity': quantity
            # }

            # # Convert the dictionary to a JSON string to store in items_json
            # items_json = json.dumps(items_dict)

            # # Store the order in the database
            # order = Orders.objects.create(
            #     name="Guest",  # Or you can replace this with an actual name if available
            #     email="",  # Optionally set an email if available
            #     address="Sample Address",  # You can replace this with a real address
            #     city="Sample City",  # Example city
            #     state="Sample State",  # Example state
            #     zip_code="123456",  # Example zip code
            #     phone="1234567890",  # Example phone number
            #     amount=amount,  # The calculated amount
            #     items_json=items_json,  # Store the selected item and quantity as JSON
            #     userId=0,  # Set to 0 if the user is not logged in, otherwise use the logged-in user's ID
            # )
            # request.session.flush()  # Clear session data after order completion
            # return f"Your order for {quantity} {selected_item}(s) has been placed! Your order number is {order.order_id}. Thank you!"

#         return "Please enter a valid quantity greater than 0."

#     # If user is tracking an order
#     if request.session.get('step') == 'Track order':
#         # User has provided an order ID to track
#         if user_message.isdigit():
#             try:
#                 order_id = int(user_message)
#                 order = Orders.objects.get(order_id=order_id)

#                 # Return order details
#                 order_details = (
#                     f"Order ID: {order.order_id}\n"
#                     f"Customer: {order.name}\n"
#                     f"Items: {json.loads(order.items_json)}\n"
#                     f"Total Amount: Rs {order.amount}\n"
#                     f"Address: {order.address}, {order.city}, {order.state} - {order.zip_code}\n"
#                     f"Phone: {order.phone}\n"
#                     f"Order Status: {'Completed' if order.timestamp else 'Pending'}"
#                 )
#                 return order_details
#             except Orders.DoesNotExist:
#                 return "Sorry, we couldn't find an order with that ID. Please check and try again."

#         return "Please provide a valid order ID to track your order."
    
#     return "I didn't understand that. Please start by saying 'Hello'."

# # Helper function to return a menu of products
# def get_product_menu():
#     # Fetch all products from the database
#     products = Product.objects.all()

#     # Create the table header with clear column widths
#     menu = "Product Menu:\n"
#     menu += f"{'ID':<5}  {'Product Name':<30}  {'Price (Rs)':<10}\n"
#     menu += "-" * 60  # Line to separate header from product list

#     # Loop through the products and add them to the menu
#     for i, product in enumerate(products, 1):
#         # Format each product in a readable way
#         menu += f"{i:<5}  {product.product_name:<30}  {product.price:<10}\n"

#     return menu

# # Helper function to get a product by its index
# def get_product_by_index(index):
#     return Product.objects.all()[index]


# def chatbot_logic(user_message, request):
#     user_message = user_message.lower()

#     if user_message == '':
#         return "Hello! Welcome to our food ordering chatbot service."

#     # Greeting and selecting an option
#     if "hello" in user_message or "hi" in user_message:
#         request.session['step'] = 'select_option'
#         return "Hello! Welcome to our food ordering chatbot service. Here are your options:\n1. Place Order\n2. Track Order."

#     # Handle the main selection (Place Order, Track Order)
#     if request.session.get('step') == 'select_option':
#         return handle_main_menu_selection(user_message, request)

#     # Handle placing an order
#     if request.session.get('step') == 'Place order':
#         return handle_place_order(user_message, request)

#     # Handle selecting categories after placing an order
#     if request.session.get('step') == 'select_category':
#         return handle_select_category(user_message, request)

#     # Handle selecting an item from the category
#     if request.session.get('step') == 'select_item':
#         return handle_select_item(user_message, request)
    
#     if request.session.get('step') == 'select_quantity':
#         return handle_select_quantity(user_message, request)
    
#     if request.session.get('step') == 'confirm_order':
#         return handle_confirm_order(user_message, request)
#     # Handle tracking order
#     if request.session.get('step') == 'Track order':
#         return handle_track_order(user_message,request)

#     return "I didn't understand that. Please start by saying 'Hello'."

def chatbot_logic(user_message, request):
    user_message = user_message.lower()

    if user_message == '':
        return "Hello! Welcome to our food ordering chatbot service."

    if user_message in ["hello", "hi"]:
        # Reset cart and total price at the beginning of a new session
        request.session['cart'] = []
        request.session['total_price'] = 0
        request.session['step'] = 'select_option'
        return (
            "Hello! Welcome to our food ordering chatbot service. "
            "Here are your options:\n1. Place Order\n2. Track Order."
        )
    if request.session.get('step') == 'select_option':
        return handle_main_menu_selection(user_message, request)

    if request.session.get('step') == 'Place order':
        return handle_place_order(user_message, request)

    if request.session.get('step') == 'select_category':
        return handle_select_category(user_message, request)

    if request.session.get('step') == 'select_item':
        return handle_select_item(user_message, request)

    if request.session.get('step') == 'select_quantity':
        return handle_select_quantity(user_message, request)

    if request.session.get('step') == 'add_more_or_checkout':
        return handle_add_more_or_checkout(user_message, request)

    if request.session.get('step') == 'confirm_order':
        return handle_confirm_order(user_message, request)

    if request.session.get('step') == 'Track order':
        return handle_track_order(user_message, request)

    return "I didn't understand that. Please start by saying 'Hello'."

# Refactor the different steps into functions

def handle_main_menu_selection(user_message, request):
    if user_message == "1":
        request.session['step'] = 'Place order'
        return handle_place_order(user_message, request)
    elif user_message == "2":
        request.session['step'] = 'Track order'
        return "You selected 'Track Order'. Please provide your order ID."
    return "Please select a valid option (1 for Place Order, 2 for Track Order)."

def handle_place_order(user_message, request):
    # Display product categories as options
    categories = get_product_categories()  # Function to get categories
    request.session['step'] = 'select_category'
    
    # Create a message with available categories
    category_message = "Please select a category:\n"
    for i, category in enumerate(categories, 1):
        category_message += f"{i}. {category}\n"
    
    return category_message

def handle_select_category(user_message, request):
    categories = get_product_categories()  # Fetch categories from your database
    
    # Check if the user entered a valid category number
    if user_message.isdigit() and int(user_message) in range(1, len(categories) + 1):
        selected_category = categories[int(user_message) - 1]
        request.session['selected_category'] = selected_category
        request.session['step'] = 'select_item'
        
        # Show the items in the selected category
        items_message = f"You selected '{selected_category}'. Here are the items:\n"
        items = get_products_by_category(selected_category)  # Fetch products by category
        for i, product in enumerate(items, 1):
            items_message += f"{i}. {product.product_name} - Rs {product.price}\n"
        
        return items_message
    
    return "Please select a valid category number."

def handle_select_item(user_message, request):
    # Get the selected category and show products based on that category
    selected_category = request.session.get('selected_category')
    items = get_products_by_category(selected_category)
    
    # Check if the user entered a valid item number
    if user_message.isdigit() and int(user_message) in range(1, len(items) + 1):
        selected_item = items[int(user_message) - 1]
        request.session['selected_item'] = selected_item.product_name
        request.session['selected_item_id'] = selected_item.id  # Store the item ID for further use
        request.session['step'] = 'select_quantity'
        
        # Ask for the quantity
        return f"You selected {selected_item.product_name}. Please specify the quantity (e.g., '2')."
    
    return "Please select a valid item number."

def handle_select_quantity(user_message, request):
    # Get the selected item and validate the quantity
    selected_item_name = request.session.get('selected_item')
    selected_item_id = request.session.get('selected_item_id')

    if user_message.isdigit() and int(user_message) > 0:
        quantity = int(user_message)
        request.session['quantity'] = quantity

        # Fetch product details and calculate total price
        selected_product = Product.objects.get(id=selected_item_id)
        if selected_product:
            item_total = selected_product.price * quantity  # Correct item total
            # Add the current item total to the cumulative total in the session
            current_total = request.session.get('total_price', 0)
            new_total = current_total + item_total
            request.session['total_price'] = new_total

            # Store the item details in the cart
            cart = request.session.get('cart', [])
            cart.append({
                'item_name': selected_item_name,
                'quantity': quantity,
                'price': selected_product.price,
                'total': item_total,
            })
            request.session['cart'] = cart

            # Ask if the user wants to add more items or proceed to checkout
            request.session['step'] = 'add_more_or_checkout'
            return (
                f"You added {quantity} {selected_item_name}(s) to your cart. "
                f"Your current total is Rs {new_total}.\n"
                "Would you like to add more items? (Type 'Yes' to add more or 'No' to proceed to checkout)"
            )
        return "Sorry, I couldn't find the item details. Please try again."

    return "Please enter a valid quantity (a positive number)."

def handle_add_more_or_checkout(user_message, request):
    if user_message.lower() == 'yes':
        request.session['step'] = 'select_category'
        return handle_place_order(user_message, request)  # Show categories again

    elif user_message.lower() == 'no':
        request.session['step'] = 'confirm_order'

        # Dynamically calculate the total amount from the cart
        cart = request.session.get('cart', [])
        total_amount = 0
        cart_summary = "Here is your cart summary:\n"

        for item in cart:
            item_total = item['quantity'] * item['price']
            total_amount += item_total
            cart_summary += (
                f"- {item['quantity']} x {item['item_name']} @ Rs {item['price']} each = Rs {item_total}\n"
            )

        # Update the session with the correctly calculated total amount
        request.session['total_price'] = total_amount

        cart_summary += f"Total Amount: Rs {total_amount}\n"
        return cart_summary + "Would you like to confirm the order? (Type 'Yes' to confirm or 'No' to cancel)"

    return "Please respond with 'Yes' to add more items or 'No' to proceed to checkout."

def handle_confirm_order(user_message, request):
    # If user confirms to proceed with the order
    if user_message.lower() == 'yes':
        # Retrieve the cart and total price
        cart = request.session.get('cart', [])
        total_price = request.session.get('total_price', 0)

        # Format the cart summary
        cart_summary = "Here is your order summary:\n"
        for item in cart:
            cart_summary += f"- {item['quantity']} x {item['item_name']} @ Rs {item['price']} each = Rs {item['total']}\n"
        cart_summary += f"Total Amount: Rs {total_price}\n"

        # Save the order in the database
        items_json = json.dumps(cart)  # Store the entire cart as JSON
        user_info=User.objects.get(id=request.user.id)
        print("User",user_info)

        order = Orders.objects.create(
            name=user_info,  # Replace with actual name if available
            email=user_info.email,  # Optionally, set email
            address="",  # Replace with actual address
            city="",  # Example city
            state="",  # Example state
            zip_code="",  # Example zip code
            phone="",  # Example phone number
            amount=total_price,  # The calculated total amount
            items_json=items_json,  # Store the cart as JSON
            userId=0,  # Set to 0 if the user is not logged in
        )
        # Create an OrderUpdate record to indicate the status of the order
        order_update = OrderUpdate.objects.create(
            order_id=order.order_id,
            update_desc="Order placed successfully and is being processed.",
            # timestamp=timezone.now()  # Automatically uses the current time
        )
        # Clear session data after the order is placed
        request.session.flush()

        # Return the success message with the full cart summary
        return (
            f"{cart_summary}\nYour order has been placed! Your order number is {order.order_id}. "
            "Thank you!"
        )

    # If user cancels the order
    elif user_message.lower() == 'no':
        # Cancel the order
        request.session.flush()
        return "Your order has been cancelled. Let me know if you need anything else."

    return "Please respond with 'Yes' to confirm the order or 'No' to cancel."

def process_user_message(user_message, request):
    step = request.session.get('step', 'start')
    
    if step == 'select_quantity':
        return handle_select_quantity(user_message, request)
    elif step == 'confirm_order':
        return handle_confirm_order(user_message, request)
    else:
        return "How can I help you? Please select a category or item."

def get_product_by_id(product_id):
    """Fetch product from the database by its ID."""
    try:
        return Product.objects.get(id=product_id)
    except Product.DoesNotExist:
        return None

def handle_track_order(user_message, request):
    if user_message.isdigit():
        try:
            order_id = int(user_message)
            order = Orders.objects.get(order_id=order_id)

                # Return order details
            order_details = (
                f"Order ID: {order.order_id}\n"
                f"Customer: {order.name}\n"
                f"Items: {json.loads(order.items_json)}\n"
                f"Total Amount: Rs {order.amount}\n"
                f"Address: {order.address}, {order.city}, {order.state} - {order.zip_code}\n"
                f"Phone: {order.phone}\n"
                f"Order Status: {'Completed' if order.timestamp else 'Pending'}"
            )
            return order_details
        except Orders.DoesNotExist:
            return "Sorry, we couldn't find an order with that ID. Please check and try again."

# Helper function to get all product categories
def get_product_categories():
    # Fetch distinct categories from the Product model
    categories = Product.objects.values_list('category', flat=True).distinct()
    return categories

# Helper function to get products by category
def get_products_by_category(category):
    # Fetch products that belong to the selected category
    return Product.objects.filter(category=category)





# def chatbot_logic(user_message, request):
#     user_message = user_message.lower()

#     # Greet user and provide hotel options
#     if "hello" in user_message or "hi" in user_message:
#         request.session['step'] = 'select_hotel'
#         return "Welcome! Please select the hotel you'd like to order from:\n1. Hotel Paradise\n2. Hotel Royal\n3. Hotel Sunshine\nType the hotel number to proceed."

#     # If user is selecting a hotel
#     if request.session.get('step') == 'select_hotel':
#         if user_message in ["1", "2", "3"]:
#             hotels = {"1": "Hotel Paradise", "2": "Hotel Royal", "3": "Hotel Sunshine"}
#             request.session['selected_hotel'] = hotels[user_message]
#             request.session['step'] = 'select_item'
#             return f"You selected {hotels[user_message]}. Here is our menu:\n1. Pizza\n2. Burger\n3. Pasta\nPlease type the item number to order."
#         return "Please select a valid hotel number (1, 2, or 3)."

#     # If user is selecting an item
#     if request.session.get('step') == 'select_item':
#         if user_message in ["1", "2", "3"]:
#             items = {"1": "Pizza", "2": "Burger", "3": "Pasta"}
#             request.session['selected_item'] = items[user_message]
#             request.session['step'] = 'select_quantity'
#             return f"You selected {items[user_message]}. Please specify the quantity (e.g., '2')."
#         return "Please select a valid item number (1, 2, or 3)."

#     # If user is specifying the quantity
#     if request.session.get('step') == 'select_quantity':
#         if user_message.isdigit() and int(user_message) > 0:
#             selected_item = request.session.get('selected_item')
#             selected_hotel = request.session.get('selected_hotel')
#             quantity = int(user_message)
            
#             # Store the order in the database
#             # order = Order.objects.create(
#             #     customer_name="Guest",
#             #     food_item=selected_item,
#             #     quantity=quantity,
#             #     address="Sample Address",
#             #     phone_number="1234567890",
#             #     order_status=f"Ordered from {selected_hotel}"
#             # )
            
#             request.session.flush()  # Clear session data after order completion
#             return f"Your order for {quantity} {selected_item}(s) from {selected_hotel} has been placed! Your order number is {1234}. Thank you!"

#         return "Please enter a valid quantity greater than 0."

#     return "I didn't understand that. Please start by saying 'Hello'."

    for info in all_info_list:
        for key, value in info.items():
            if isinstance(value, datetime) and is_aware(value):
                info[key] = value.isoformat() 
            elif isinstance(value, time) and is_aware(value): 
                info[key] = value.isoformat()
