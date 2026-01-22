from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.utils import timezone

from .models import Shop, Subscription, Vendor


class SuperuserRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_superuser


class VendorRequiredMixin(LoginRequiredMixin):
    def dispatch(self, request, *args, **kwargs):
        # Check if the user is authenticated
        if not request.user.is_authenticated:
            return redirect("auth_login")

        # Check if the user is staff
        if not request.user.is_staff:
            raise PermissionDenied()

        if not request.user.is_superuser:
            # Get the vendor associated with the user
            try:
                vendor = Vendor.objects.get(user=request.user)
            except Vendor.DoesNotExist:
                print("vendor not found")
                return redirect("main:vendor_profile")

            # Check if the vendor is blocked
            if vendor.is_blocked:
                print("vendor blocked")
                return redirect("main:vendor_blocked")

        # Continue with the regular view dispatch
        return super().dispatch(request, *args, **kwargs)


class ShopRequiredMixin(LoginRequiredMixin):
    def dispatch(self, request, *args, **kwargs):
        # Check if the user is authenticated
        if not request.user.is_authenticated:
            return redirect("auth_login")

        # Check if the user is staff
        if not self.request.user.is_staff:
            # Check if the user's associated shop exists
            if not Shop.objects.filter(user=request.user).exists():
                print("Shop not found")
                return redirect("main:shop_profile")
            else:
                shop = Shop.objects.get(user=request.user)

                # Check if the shop is blocked
                if shop.is_blocked:
                    print("shop blocked")
                    return redirect("main:shop_blocked")
                elif shop.expiry_date < timezone.now().date():
                    print("shop expired")
                    return redirect("main:shop_expired")

        # Continue with the regular view dispatch
        return super().dispatch(request, *args, **kwargs)


class SubscriptionRequired(LoginRequiredMixin):
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_superuser:
            try:
                vendor = Vendor.objects.get(user=request.user)
                active_subscriptions = Subscription.objects.filter(vendor=vendor).filter(
                    start_date__lte=timezone.now().date(),
                    end_date__gte=timezone.now().date(),
                )
                if active_subscriptions.exists():
                    return super().dispatch(request, *args, **kwargs)
                else:
                    return redirect("main:vendorsubscription_list")

            except Vendor.DoesNotExist:
                return redirect("main:vendor_profile")

        return super().dispatch(request, *args, **kwargs)
