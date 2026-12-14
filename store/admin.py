from django.contrib import admin
from .models import *
from django.http import HttpResponseRedirect
from django.shortcuts import reverse
from django.utils import timezone
# Register your models here.


class ProductAdmin(admin.ModelAdmin):
    readonly_fields = ('allegro_offer_id', 'olx_offer_id')

    def response_add(self, request, obj, post_url_continue=None):
        if obj.allegro_action == 'no_action' and obj.olx_action == 'no_action':
            obj.save()
            return super().response_add(request, obj)

        elif obj.allegro_action != 'no_action' and obj.olx_action == 'no_action':
            action = obj.allegro_action
            obj.allegro_action = 'no_action'
            obj.save()
            allegro_token, created_allegro = Token.objects.get_or_create(name="allegro")
            if not allegro_token.authorized:
                return HttpResponseRedirect(reverse('Auth_site'))
            else:
                return HttpResponseRedirect(reverse('allegro-callback', args=(obj.id, str(action)))  + f'?OLX={None}' )

        elif obj.olx_action != 'no_action' and obj.allegro_action == 'no_action':
            action = obj.olx_action
            obj.olx_action = 'no_action'
            obj.save()
            olx_token, created_olx = Token.objects.get_or_create(name="olx")
            if not olx_token.authorized:
                return HttpResponseRedirect(reverse('Auth_site'))
            else:
                return HttpResponseRedirect(reverse('olx-callback', args=(obj.id, str(action))))

        else:
            allegro_action = obj.allegro_action
            olx_action = obj.olx_action
            obj.allegro_action = 'no_action'
            obj.olx_action = 'no_action'
            obj.save()
            allegro_token, created_allegro = Token.objects.get_or_create(name="allegro")
            olx_token, created_olx = Token.objects.get_or_create(name="olx")
            if not allegro_token.authorized or not olx_token.authorized:
                return HttpResponseRedirect(reverse('Auth_site'))
            else:
                return HttpResponseRedirect(reverse('allegro-callback', args=[obj.id, str(allegro_action)]) + f'?olx={olx_action}')

    def response_change(self, request, obj):
        if obj.allegro_action == 'no_action' and obj.olx_action == 'no_action':
            obj.save()
            return super().response_change(request, obj)
        elif obj.allegro_action != 'no_action' and obj.olx_action == 'no_action':
            action = obj.allegro_action
            obj.allegro_action = 'no_action'
            obj.save()
            allegro_token, created_allegro = Token.objects.get_or_create(name="allegro")
            if not allegro_token.authorized:
                return HttpResponseRedirect(reverse('Auth_site'))
            else:
                return HttpResponseRedirect(reverse('allegro-callback', args=(obj.id, str(action))) + f'?OLX={None}')
        elif obj.olx_action != 'no_action' and obj.allegro_action == 'no_action':
            action = obj.olx_action
            obj.olx_action = 'no_action'
            obj.save()
            olx_token, created_olx = Token.objects.get_or_create(name="olx")
            if not olx_token.authorized:
                return HttpResponseRedirect(reverse('Auth_site'))
            else:
                return HttpResponseRedirect(reverse('olx-callback', args=(obj.id, str(action))))
        else:
            allegro_action = obj.allegro_action
            olx_action = obj.olx_action
            obj.allegro_action = 'no_action'
            obj.olx_action = 'no_action'
            obj.save()
            allegro_token, created_allegro = Token.objects.get_or_create(name="allegro")
            olx_token, created_olx = Token.objects.get_or_create(name="olx")
            if not allegro_token.authorized or not olx_token.authorized:
                return HttpResponseRedirect(reverse('Auth_site'))
            else:
                return HttpResponseRedirect(reverse('allegro-callback', args=[obj.id, str(allegro_action)]) + f'?OLX={olx_action}')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0  # To hide the extra empty forms for OrderItem
    readonly_fields = ['product', 'quantity']  # Lista pól, które mają być tylko do odczytu

    def has_add_permission(self, request, obj=None):
        return False  # Wyłącz możliwość dodawania nowych ShippingAddress

    def has_delete_permission(self, request, obj=None):
        return False


class ShippingAddressInline(admin.TabularInline):
    model = ShippingAddress
    extra = 0  # To hide the extra empty forms for ShippingAddress
    readonly_fields = ['address', 'city', 'state', 'zipcode', 'country']  # Lista pól, które mają być tylko do odczytu
    exclude = ['customer']

    def has_add_permission(self, request, obj=None):
        return False  # Wyłącz możliwość dodawania nowych ShippingAddress

    def has_delete_permission(self, request, obj=None):
        return False


class OrderAdmin(admin.ModelAdmin):
    list_display = ('customer_info', 'date_ordered', 'payment_complete', 'get_cart_total', 'sended_to_customer')
    inlines = [OrderItemInline, ShippingAddressInline]
    list_filter = ['payment_complete', 'sended_to_customer']

    def get_queryset(self, request):
        # Pobierz domyśczą kolejność rekordów
        queryset = super().get_queryset(request)
        # Dodaj dodatkowe sortowanie, które umieści zamówienia z complete=True na górze
        queryset = queryset.order_by('-sended_to_customer', '-date_ordered')
        return queryset

    def display_order_items(self, obj):
        order_items = obj.orderitem_set.all()
        return ", ".join([str(order_item) for order_item in order_items])
    display_order_items.short_description = 'Order Items'

    def customer_info(self, obj):
        if obj.customer:
            return f"{obj.customer.name} | {obj.customer.phone_number} | {obj.customer.email}"
        return "Brak informacji o kliencie"

    customer_info.short_description = 'Customer Info'

    readonly_fields = ['date_ordered', 'transaction_id']


admin.site.register(Customer)
admin.site.register(Product, ProductAdmin)
admin.site.register(Order, OrderAdmin)
admin.site.register(OrderItem)
admin.site.register(ShippingAddress)
admin.site.register(Category)
admin.site.register(Subcategory)
admin.site.register(Token)
