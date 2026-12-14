from .platform_senders import *
from .forms import MyForm
from django.shortcuts import render, redirect
from store.models import Product, Token, Customer
from django.http import HttpResponse

import urllib3

urllib3.disable_warnings()


def Auth(request):
    return get_auth_code()


def Auth_callback(request):
    olx_token, created = Token.objects.get_or_create(name="olx")
    if not olx_token.authorized:
        code = request.GET.get('code')
        result = get_access_token(code)

        if isinstance(result, HttpResponse):
            return response_5_second_redirection(result, "/Auth_site/")
        else:
            return redirect('Auth_site')
    else:
        return redirect('Auth_site')


def callback(request, product_id, action):
    product = Product.objects.get(id=product_id)
    id_cat = get_olxid_of_product_category(product)
    is_leaf = is_category_leaf(id_cat)

    if isinstance(is_leaf, HttpResponse):
        return response_5_second_redirection(is_leaf)
    elif not is_leaf:
        return response_5_second_redirection("Nie można dodać produktu w tej kategorii - kategoria nie jest lisciem")
    elif is_leaf:
        request.session['product_id'] = product_id

        if action == 'add' or action == 'change':
            result = get_required_parameters(id_cat)

            if isinstance(result, HttpResponse):
                return response_5_second_redirection(result)
            else:
                params = result

            request.session['olx_params'] = params
            request.session['action'] = action
            return redirect("/olx/get_form")
        elif action == 'delete':
            return redirect("/olx/end_offer")


def get_form(request):
    params = request.session.get('olx_params')
    action = request.session.get('action')
    if request.method == 'POST':
        product_form = MyForm(request.POST, form_data=params)
        if product_form.is_valid():
            olx_params = []
            for name in product_form.fields.keys():
                if product_form.multiple[name]:
                    olx_params.append({"code": product_form.codes[name],
                                       "value": None, "values": [str(product_form.cleaned_data[name])]})
                else:
                    olx_params.append({"code": product_form.codes[name],
                                       "value": str(product_form.cleaned_data[name]), "values": []})
            request.session['olx_params'] = olx_params
            if action == 'add':
                return redirect("/olx/create_offer/")
            elif action == 'change':
                return redirect("/olx/change_offer/")
        else:
            return render(request, 'olx/olxform.html', {'product_form': product_form})
    else:
        product_form = MyForm(form_data=params)
        return render(request, 'olx/olxform.html', {'product_form': product_form})


def create_offer(request):
    product_params = request.session.get('olx_params')
    prod_id = request.session.get('product_id')
    product = Product.objects.get(id=prod_id)
    user = request.user
    customer = Customer.objects.get(user=user)

    id_cat = get_olxid_of_product_category(product)

    try:
        olx_token = Token.objects.get(name="olx")
        token = olx_token.access_token
        url = ENV_URL + "adverts/"
        headers = {'Authorization': 'Bearer ' + token, 'Accept': "application/json",
                   'Content-Type': 'application/json', "Version": "2.0"}

        product_data = {
            "title": str(product.name),
            "description": str(product.description),
            "category_id": id_cat,
            "advertiser_type": "private",
            "contact": {
                "name": str(customer.name),
                "phone": str(customer.phone_number),
            },
            "location": {
                "city_id": 8959,
                "district_id": 259,
            },
            "images": [{'url': SITE + str(product.imageURL)}],
            "price": {
                "value": str(product.price),
                "currency": "PLN",
                "negotiable": False,
                "trade": False,
                "budget": False
            },
            "attributes": product_params,
        }
        result = requests.post(url, headers=headers, json=product_data, verify=False, timeout=10)
        if result.status_code == 200:
            product_data = result.json()
            product.olx_offer_id = str(product_data['data']['id'])
            product.save()
            return redirect("/admin/store/product")
        else:
            return response_5_second_redirection(result)

    except requests.exceptions.HTTPError as err:
        return response_5_second_redirection(err)


def end_offer(request):
    olx_token = Token.objects.get(name="olx")
    token = olx_token.access_token
    prod_id = request.session.get('product_id')
    product = Product.objects.get(id=prod_id)

    if product.olx_offer_id == 'not added':
        return response_5_second_redirection("Produkt nie jest dodany na OLX")
    else:
        deactivate_advert_url = ENV_URL + "adverts/" + str(product.olx_offer_id) + "/commands"
        headers = {'Authorization': 'Bearer ' + token, 'Accept': "application/json",
                   'Content-Type': 'application/json', "Version": "2.0"}
        deactivate_advert_data = {
            "command": "deactivate",
            "is_success": True
        }
        response = requests.post(deactivate_advert_url, json=deactivate_advert_data, headers=headers)
        if response.status_code == 204:
            headers = {'Authorization': 'Bearer ' + token, 'Accept': "application/json", "Version": "2.0"}
            end_product_url = ENV_URL + "adverts/" + str(product.olx_offer_id)
            response = requests.delete(end_product_url, headers=headers, verify=False)
            if response.status_code == 204:
                product.olx_offer_id = 'not added'
                product.save()
                return redirect("/admin/store/product")
            else:
                return response_5_second_redirection(str(response.status_code) + str(response.text))
        else:
            return response_5_second_redirection(str(response.status_code) + str(response.text))


def change_offer(request):
    olx_token = Token.objects.get(name="olx")
    token = olx_token.access_token
    product_params = request.session.get('olx_params')
    prod_id = request.session.get('product_id')
    product = Product.objects.get(id=prod_id)
    user = request.user
    customer = Customer.objects.get(user=user)

    if product.olx_offer_id == "not added":
        return response_5_second_redirection("Produkt nie jest dodany na OLX")
    else:
        id_cat = get_olxid_of_product_category(product)

        change_product_url = ENV_URL + "adverts/" + str(product.olx_offer_id)
        headers = {'Authorization': 'Bearer ' + token, 'Accept': "application/json",
                   'Content-Type': 'application/json', "Version": "2.0"}

        product_data = {
            "title": str(product.name),
            "description": str(product.description),
            "category_id": id_cat,
            "advertiser_type": "private",
            "contact": {
                "name": str(customer.name),
                "phone": str(customer.phone_number),
            },
            "location": {
                "city_id": 8959,
                "district_id": 259,
            },
            "images": [{'url': SITE + str(product.imageURL)}],
            "price": {
                "value": str(product.price),
                "currency": "PLN",
                "negotiable": False,
                "trade": False,
                "budget": False
            },
            "attributes": product_params,
        }
        response = requests.put(change_product_url, headers=headers, json=product_data, verify=True,
                                allow_redirects=True)
        if response.status_code == 200:
            return redirect("/admin/store/product")
        else:
            return response_5_second_redirection(str(response.status_code) + str(response.text))
