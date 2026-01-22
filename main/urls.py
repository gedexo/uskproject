from django.urls import path

from . import views

app_name = "main"

urlpatterns = [
    path("", views.IndexView.as_view(), name="index"),
    path(
        "accounts/register/",
        views.UserRegisterView.as_view(),
        name="registration_register",
    ),
    path("dash/admin/", views.AdminIndexView.as_view(), name="admin_index"),
    path("dash/vendor/", views.VendorIndexView.as_view(), name="vendor_index"),
    path("dash/shop/", views.ShopIndexView.as_view(), name="shop_index"),
    path("blocked/vendor/", views.VendorBlockedView.as_view(), name="vendor_blocked"),
    path("blocked/shop/", views.ShopBlockedView.as_view(), name="shop_blocked"),
    path("expired/shop/", views.ShopExpiredView.as_view(), name="shop_expired"),
    path("profile/vendors/", views.SelfVendorUpdateView.as_view(), name="vendor_profile"),
    path("profile/shops/", views.SelfShopUpdateView.as_view(), name="shop_profile"),
    path("vendors/new/", views.VendorCreateView.as_view(), name="vendor_new"),
    path(
        "vendor/subscriptions/",
        views.VendorSubscriptionListView.as_view(),
        name="vendorsubscription_list",
    ),
    path("vendors/", views.VendorListView.as_view(), name="vendor_list"),
    path("vendors/<int:pk>/", views.VendorDetailView.as_view(), name="vendor_detail"),
    path("vendors/<int:pk>/edit/", views.VendorUpdateView.as_view(), name="vendor_edit"),
    path("shops/new/", views.ShopCreateView.as_view(), name="shop_new"),
    path("shops/", views.ShopListView.as_view(), name="shop_list"),
    path("shops/<int:pk>/", views.ShopDetailView.as_view(), name="shop_detail"),
    path("shops/<int:pk>/edit/", views.ShopUpdateView.as_view(), name="shop_edit"),
    path("plans/new/", views.SubscriptionPlanCreateView.as_view(), name="plan_new"),
    path("plans/", views.SubscriptionPlanListView.as_view(), name="plan_list"),
    path(
        "plans/<int:pk>/detail/",
        views.SubscriptionPlanDetailView.as_view(),
        name="plan_detail",
    ),
    path(
        "plans/<int:pk>/edit/",
        views.SubscriptionPlanUpdateView.as_view(),
        name="plan_edit",
    ),
    path("subscriptions/", views.SubscriptionListView.as_view(), name="subscription_list"),
    path("new/users/", views.UserCreateView.as_view(), name="user_new"),
    path("users/", views.UserListView.as_view(), name="user_list"),
    path("edit/users/<int:pk>/", views.UserUpdateView.as_view(), name="user_edit"),
    path("posters/new/", views.PosterCreateView.as_view(), name="poster_new"),
    path("posters/<int:pk>/edit/", views.PosterUpdateView.as_view(), name="poster_edit"),
    path(
        "posters/<int:pk>/delete/",
        views.PosterDeleteView.as_view(),
        name="poster_delete",
    ),
    path("checkout/<str:pk>/", views.CheckoutView.as_view(), name="checkout"),
    path("paymenthandler/<str:pk>/", views.CallbackView.as_view(), name="paymenthandler"),
    path(
        "notifications/new/",
        views.NotificationCreateView.as_view(),
        name="notification_new",
    ),
    path("notifications/", views.NotificationListView.as_view(), name="notification_list"),
    path(
        "notifications/<int:pk>/",
        views.NotificationDetailView.as_view(),
        name="notification_detail",
    ),
    path(
        "notifications/<int:pk>/edit/",
        views.NotificationUpdateView.as_view(),
        name="notification_edit",
    ),
    path(
        "notifications/<int:pk>/delete/",
        views.NotificationDeleteView.as_view(),
        name="notification_delete",
    ),
    path("support/info/", views.SupportView.as_view(), name="support_view"),
]
