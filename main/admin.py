from django.contrib import admin
from django.contrib.auth.models import User
from django.utils.translation import gettext_lazy as _
from import_export.admin import ImportExportActionModelAdmin
from registration.models import RegistrationProfile

from .models import (
    Notification,
    Order,
    Poster,
    Shop,
    Subscription,
    SubscriptionPlan,
    Vendor,
)

admin.site.unregister(RegistrationProfile)
admin.site.unregister(User)


class UserTypeFilter(admin.SimpleListFilter):
    title = _("User Type")
    parameter_name = "user_type"

    def lookups(self, request, model_admin):
        return (
            ("shop", _("Shop User")),
            ("vendor", _("Vendor User")),
            ("other", _("Other User")),
        )

    def queryset(self, request, queryset):
        if self.value() == "shop":
            return queryset.filter(shop__isnull=False)
        elif self.value() == "vendor":
            return queryset.filter(vendor__isnull=False)
        elif self.value() == "other":
            return queryset.filter(shop__isnull=True, vendor__isnull=True)
        else:
            return queryset


@admin.register(User)
class UserAdmin(ImportExportActionModelAdmin):
    list_display = ("username", "email", "user_type", "date_joined")
    list_filter = (UserTypeFilter,)
    search_fields = ["username", "email"]

    def user_type(self, obj):
        if obj.is_superuser:
            return "Super Admin"
        elif Shop.objects.filter(user=obj).exists():
            return "Shop User"
        elif Vendor.objects.filter(user=obj).exists():
            return "Vendor User"
        else:
            return "Other"

    user_type.short_description = "User Type"


@admin.register(Vendor)
class VendorAdmin(ImportExportActionModelAdmin):
    list_display = (
        "name",
        "user",
        "phone",
        "active_subscription_count",
        "active_subscription_expiries",
    )
    list_filter = ("name", "user")
    autocomplete_fields = ("user",)
    search_fields = ("name", "user__username", "address", "phone")


@admin.register(Shop)
class ShopAdmin(ImportExportActionModelAdmin):
    list_display = ("name", "vendor", "phone")
    list_filter = ("name", "vendor")
    autocomplete_fields = ("vendor",)
    search_fields = ("name", "vendor__name")


@admin.register(Poster)
class PosterAdmin(ImportExportActionModelAdmin):
    list_display = ("title", "vendor", "description", "created_at", "updated_at")
    list_filter = ("title", "vendor", "created_at", "updated_at")
    autocomplete_fields = ("vendor",)


@admin.register(SubscriptionPlan)
class SubscriptionPlanAdmin(ImportExportActionModelAdmin):
    list_display = ("name", "shop_count", "validity", "posters_count", "price")
    list_filter = ("name", "posters_count", "validity", "posters_count", "price")
    search_fields = ("name",)


@admin.register(Subscription)
class SubscriptionAdmin(ImportExportActionModelAdmin):
    list_display = ("vendor", "plan", "created_at", "start_date", "end_date")
    list_filter = ("vendor", "plan", "created_at")
    autocomplete_fields = ("vendor", "plan")


@admin.register(Order)
class OrderAdmin(ImportExportActionModelAdmin):
    list_display = (
        "vendor",
        "plan",
        "created_at",
        "razorpay_payment_id",
        "razorpay_order_id",
        "is_paid",
    )
    list_filter = ("vendor",)


@admin.register(Notification)
class NotificationAdmin(ImportExportActionModelAdmin):
    list_display = ("vendor", "title", "created_at")
    list_filter = ("vendor", "created_at")
    autocomplete_fields = ("vendor",)
    search_fields = ("title",)
