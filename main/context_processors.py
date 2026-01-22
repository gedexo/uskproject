from django.conf import settings
from django.contrib.sites.models import Site
from django.utils import timezone

from .models import Notification, Shop, Subscription, Vendor


def main_context(request):
    domain = request.META.get("HTTP_HOST", "")
    site_name = "USK Login"
    footer_text = "Copyright USK Login. All rights reserved."
    attribution_text = "Designed by <a href='http://bruvsha.com'>Bruvsha LLP</a>"
    logo_url = "/static/main/images/logo.png"
    favicon_url = "/static/main/images/favicon.png"
    auth_name = ""
    auth_phone = ""
    allowed_posters = 0
    allowed_shops = 0

    notifications = Notification.objects.none()
    active_subscriptions = Subscription.objects.none()

    if request.user.is_authenticated:
        if request.user.is_superuser:
            auth_name = "Administrator"
        else:
            try:
                vendor = Vendor.objects.get(user=request.user)
                logo_url = vendor.logo.url if vendor.logo else logo_url
                favicon_url = vendor.favicon.url if vendor.favicon else favicon_url
                auth_name = vendor.name
                auth_phone = vendor.phone

                active_subscriptions = Subscription.objects.filter(vendor=Vendor.objects.get(user=request.user)).filter(
                    start_date__lte=timezone.now().date(),
                    end_date__gte=timezone.now().date(),
                )
                allowed_posters = sum([s.plan.posters_count for s in active_subscriptions])
                allowed_shops = sum([s.plan.shop_count for s in active_subscriptions])

            except Vendor.DoesNotExist:
                try:
                    shop = Shop.objects.get(user=request.user)
                    logo_url = shop.vendor.logo.url if shop.vendor.logo else logo_url
                    favicon_url = shop.vendor.favicon.url if shop.vendor.favicon else favicon_url
                    auth_name = shop.name
                    auth_phone = shop.phone
                    notifications = Notification.objects.filter(vendor=shop.vendor)
                except Shop.DoesNotExist:
                    auth_name = "USK Login"
    else:
        auth_name = "Guest"

    if not Site.objects.filter(pk=settings.SITE_ID).exists():
        new_site = Site(pk=settings.SITE_ID, domain=domain, name=site_name)
        new_site.save()

    return {
        "domain": domain,
        "site_name": site_name,
        "footer_text": footer_text,
        "attribution_text": attribution_text,
        "logo_url": logo_url,
        "favicon_url": favicon_url,
        "auth_name": auth_name,
        "auth_phone": auth_phone,
        "notifications": notifications,
        "active_subscriptions": active_subscriptions,
        "allowed_posters": allowed_posters,
        "allowed_shops": allowed_shops,
    }
