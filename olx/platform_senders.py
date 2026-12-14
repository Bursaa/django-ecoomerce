import requests
import json
import os
from django.utils import timezone
from django.shortcuts import redirect, HttpResponse
from store.models import Product, Token
import datetime

# important settings for olx configurations
CLIENT_ID = os.environ.get("OLX_CLIENT_ID", "")
CLIENT_SECRET = os.environ.get("OLX_CLIENT_SECRET", "")
ENV_URL = "https://www.olx.pl/api/partner/"
TOKEN_URL = "https://www.olx.pl/api/open/oauth/token"

SITE = os.environ["OLX_SITE_URL"]
REDIRECT_URI = SITE.rstrip("/") + "/olx/Auth_callback/"


def response_5_second_redirection(data, redirect_url="/admin/store/product"):
    response = HttpResponse(data)
    response['Refresh'] = '10;url=' + redirect_url
    return response


def get_olxid_of_product_category(product):
    try:
        return product.subcategory.olx_id
    except:
        return product.category.olx_id


def get_auth_code():
    olx_auth_url = "https://www.olx.pl/oauth/authorize/?client_id=" + CLIENT_ID + "&response_type=code" + \
                   "&scope=read+write+v2"
    return redirect(olx_auth_url)


def get_access_token(authorization_code):
    payload = {
              "grant_type": "authorization_code",
              "client_id": CLIENT_ID,
              "client_secret": CLIENT_SECRET,
              "code": str(authorization_code),
              "scope": "v2 read write",
            }
    access_token_response = requests.post(TOKEN_URL, json=payload, verify=False)
    try:
        tokens = json.loads(access_token_response.text)
        olx_token, created = Token.objects.get_or_create(name="olx")
        olx_token.access_token = tokens['access_token']
        olx_token.refresh_token = tokens['refresh_token']
        olx_token.time_of_invalidation = timezone.now() + timezone.timedelta(seconds=int(tokens['expires_in']))
        olx_token.authorized = True
        olx_token.save()
        return tokens["access_token"]
    except requests.exceptions.HTTPError as err:
        return response_5_second_redirection(err, "/Auth_site/")


def get_required_parameters(category_id):
    olx_token = Token.objects.get(name="olx")
    token = olx_token.access_token
    to_form = []
    parameters_url = ENV_URL + "categories/" + str(category_id) + "/attributes"
    headers = {'Authorization': 'Bearer ' + token, 'Accept': "application/json", 'Version': '2.0'}

    response = requests.get(parameters_url, headers=headers, verify=False)
    try:
        parameters_dict = response.json()
        for parameter in parameters_dict['data']:
            if parameter['validation']['required'] and parameter['validation']['type'] == 'attribute':
                param = {'label': parameter['label'], 'numeric': parameter['validation']['numeric'], 'values': [],
                         'multiple': parameter['validation']['allow_multiple_values'], 'code': parameter['code'],
                         'restrictions': {'min': None, 'max': None}}
                if len(parameter['values']) > 0:
                    for element in parameter['values']:
                        param['values'].append(element)
                else:
                    if parameter['validation']['min'] is not None:
                        param['restrictions']['min'] = parameter['validation']['min']
                    if parameter['validation']['max'] is not None:
                        param['restrictions']['max'] = parameter['validation']['max']
                to_form.append(param)
        return to_form
    except requests.exceptions.HTTPError as err:
        return response_5_second_redirection(err)


def is_category_leaf(category_id):
    try:
        olx_token = Token.objects.get(name="olx")
        token = olx_token.access_token
        url = ENV_URL + "categories/" + str(category_id)
        headers = {'Authorization': 'Bearer ' + token, 'Accept': "application/json", "Version": "2.0"}
        category = requests.get(url, headers=headers, verify=False)
        cat = category.json()
        is_leaf = cat['data']['is_leaf']
        return is_leaf
    except requests.exceptions.HTTPError as err:
        return response_5_second_redirection(err)


# Tasks
def refresh_olx_token_every_4_hours():
    try:
        olx_token = Token.objects.get(name="olx")
        refresh_token = olx_token.refresh_token
        data = {
                'grant_type': 'refresh_token',
                'refresh_token': refresh_token,
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
                }
        access_token_response = requests.post(TOKEN_URL, json=data, verify=False)
        tokens = json.loads(access_token_response.text)
        olx_token.access_token = tokens['access_token']
        olx_token.refresh_token = tokens['refresh_token']
        olx_token.time_of_invalidation = timezone.now() + datetime.timedelta(seconds=int(tokens['expires_in']))
        olx_token.authorized = True
        olx_token.save()
    except requests.exceptions.HTTPError as err:
        print("Failed to refresh token, because of HTTP error: ", err)


def refresh_advert_every_day():
    olx_token = Token.objects.get(name="olx")
    token = olx_token.access_token
    for product in Product.objects.exclude(olx_offer_id="not added"):
        try:
            refresh_advert_url = ENV_URL + "adverts/" + str(product.olx_offer_id) + "/commands"
            headers = {'Authorization': 'Bearer ' + token, 'Accept': "application/json",
                       'Content-Type': 'application/json', "Version": "2.0"}
            refresh_advert_data = {
                    "command": "activate",
                    "is_success": True
                }
            response = requests.post(refresh_advert_url, json=refresh_advert_data, headers=headers, verify=False)
        except requests.exceptions.HTTPError as err:
            print("Failed to refresh advert, because of HTTP error: ", err)


def check_time_of_invalidation():
    time_now = timezone.now()
    token = Token.objects.get(name="olx")
    if token.time_of_invalidation is not None:
        if token.time_of_invalidation < time_now:
            token.authorized = False
            token.save()



