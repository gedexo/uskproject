import razorpay
from django.conf import settings
from django.contrib.auth import authenticate, login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View, generic
from django.views.decorators.csrf import csrf_exempt
from django.views.generic.edit import DeleteView, UpdateView
from registration.views import RegistrationView

from .forms import (
    SelfShopEditForm,
    ShopCreateForm,
    ShopEditForm,
    VendorCreateForm,
    VendorEditForm,
    VendorUpdateForm,
)
from .mixins import (
    ShopRequiredMixin,
    SubscriptionRequired,
    SuperuserRequiredMixin,
    VendorRequiredMixin,
)
from .models import (
    Notification,
    Order,
    Poster,
    Shop,
    Subscription,
    SubscriptionPlan,
    Vendor,
)

client = razorpay.Client(auth=(settings.RAZOR_PAY_KEY, settings.RAZOR_PAY_SECRET))


class UserRegisterView(RegistrationView):
    success_url = reverse_lazy("main:index")

    def register(self, form):
        new_user = User.objects.create_user(
            username=form.cleaned_data["username"],
            password=form.cleaned_data["password1"],
            email=form.cleaned_data["email"],
        )
        new_user.is_staff = True
        new_user.save()

        user = authenticate(
            self.request,
            username=form.cleaned_data["username"],
            password=form.cleaned_data["password1"],
        )
        if user is not None:
            login(self.request, user)

        return new_user


class IndexView(LoginRequiredMixin, generic.ListView):
    def get(self, request, *args, **kwargs):
        if request.user.is_superuser:
            return redirect("main:admin_index")
        elif request.user.is_staff:
            return redirect("main:vendor_index")
        else:
            return redirect("main:shop_index")


class ShopExpiredView(LoginRequiredMixin, generic.TemplateView):
    template_name = "main/shop_expired.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["shop"] = Shop.objects.filter(user=self.request.user).first()
        return context


class ShopBlockedView(LoginRequiredMixin, generic.TemplateView):
    template_name = "main/shop_blocked.html"


class SelfShopUpdateView(LoginRequiredMixin, generic.FormView):
    model = Shop
    template_name = "main/shop_update.html"
    success_url = reverse_lazy("main:index")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Shop"
        return context

    def get_form(self, form_class=None):
        if Shop.objects.filter(user=self.request.user).exists():
            return SelfShopEditForm(instance=Shop.objects.get(user=self.request.user), **self.get_form_kwargs())
        else:
            return SelfShopEditForm(**self.get_form_kwargs())

    def form_valid(self, form):
        data = form.save(commit=False)
        data.user = self.request.user
        data.save()
        print(data)
        return super().form_valid(form)


class ShopDetailView(LoginRequiredMixin, generic.DetailView):
    model = Shop
    template_name = "main/shop_detail.html"
    context_object_name = "shop"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Shop"
        return context

    def get_queryset(self):
        if self.request.user.is_superuser:
            return Shop.objects.all()
        elif Vendor.objects.filter(user=self.request.user).exists():
            return Shop.objects.filter(vendor=Vendor.objects.get(user=self.request.user))
        elif Shop.objects.filter(user=self.request.user).exists():
            return Shop.objects.filter(vendor=Shop.objects.get(user=self.request.user).vendor)
        else:
            return Shop.objects.none()


class ShopIndexView(ShopRequiredMixin, generic.ListView):
    context_object_name = "posters"
    paginate_by = 50
    template_name = "main/shop_index.html"

    def get_queryset(self):
        return Poster.objects.filter(vendor=Shop.objects.get(user=self.request.user).vendor)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Home"
        context["shop"] = Shop.objects.get(user=self.request.user)
        return context


# Vendor Required Views
class VendorBlockedView(LoginRequiredMixin, generic.TemplateView):
    template_name = "main/vendor_blocked.html"


class SelfVendorUpdateView(LoginRequiredMixin, generic.FormView):
    model = Vendor
    template_name = "main/vendor_update.html"
    success_url = reverse_lazy("main:index")

    def get_form(self, form_class=None):
        if Vendor.objects.filter(user=self.request.user).exists():
            return VendorEditForm(
                self.request.POST or None,
                self.request.FILES or None,
                instance=Vendor.objects.get(user=self.request.user),
            )
        else:
            return VendorEditForm(self.request.POST or None, self.request.FILES or None)

    def form_valid(self, form):
        data = form.save()
        data.user = self.request.user
        data.save()
        print("data is saved")
        return super().form_valid(form)

    def form_invalid(self, form):
        print("data is not saved", form.errors)
        return super().form_invalid(form)


class VendorIndexView(VendorRequiredMixin, generic.ListView):
    context_object_name = "posters"
    paginate_by = 50
    template_name = "main/vendor_index.html"

    def get_queryset(self):
        return Poster.objects.filter(vendor=Vendor.objects.get(user=self.request.user))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Home"
        context["vendor"] = Vendor.objects.get(user=self.request.user)
        active_subscriptions = Subscription.objects.filter(vendor=Vendor.objects.get(user=self.request.user)).filter(
            start_date__lte=timezone.now().date(), end_date__gte=timezone.now().date()
        )
        context["has_active_subscription"] = active_subscriptions.exists()
        return context


class VendorSubscriptionListView(VendorRequiredMixin, generic.ListView):
    template_name = "main/subscription_list.html"
    context_object_name = "subscriptions"
    paginate_by = 50

    def get_queryset(self):
        if self.request.user.is_superuser:
            return Subscription.objects.filter()
        elif self.request.user.is_staff:
            return Subscription.objects.filter(vendor=Vendor.objects.get(user=self.request.user))
        else:
            return Subscription.objects.none()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "My Subscriptions"
        context["has_active_subscription"] = any(subscription.is_active() for subscription in self.get_queryset())
        return context


class SubscriptionPlanListView(VendorRequiredMixin, generic.ListView):
    template_name = "main/subscriptionplan_list.html"
    context_object_name = "plans"
    paginate_by = 50

    def get_queryset(self):
        if self.request.user.is_superuser:
            return SubscriptionPlan.objects.all()
        else:
            return SubscriptionPlan.objects.filter(is_customized=False)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Subscription Plans"
        return context


class SubscriptionPlanDetailView(VendorRequiredMixin, generic.DetailView):
    model = SubscriptionPlan
    template_name = "main/subscriptionplan_detail.html"
    context_object_name = "plan"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Subscription Plan"
        return context


class ShopListView(VendorRequiredMixin, SubscriptionRequired, generic.ListView):
    template_name = "main/shop_list.html"
    context_object_name = "shops"
    paginate_by = 50

    def get_queryset(self):
        if self.request.user.is_superuser:
            qs = Shop.objects.all()
        elif Vendor.objects.filter(user=self.request.user).exists():
            qs = Shop.objects.filter(vendor=Vendor.objects.get(user=self.request.user))
        elif Shop.objects.filter(user=self.request.user).exists():
            qs = Shop.objects.filter(vendor=Shop.objects.get(user=self.request.user).vendor)
        else:
            qs = Shop.objects.none()
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Shops"
        return context


class PosterCreateView(VendorRequiredMixin, SubscriptionRequired, generic.CreateView):
    model = Poster
    template_name = "main/poster_create.html"
    fields = "__all__"
    success_url = reverse_lazy("main:index")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Subscription Plan"
        context["vendor"] = Vendor.objects.get(user=self.request.user) if Vendor.objects.filter(user=self.request.user).exists() else None
        return context

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if not self.request.user.is_superuser:
            form.fields["vendor"].queryset = Vendor.objects.filter(user=self.request.user)
        return form


class PosterUpdateView(VendorRequiredMixin, SubscriptionRequired, UpdateView):
    model = Poster
    template_name = "main/poster_update.html"
    fields = ("title", "description", "image", "aspect_ratio")

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied()
        if not Poster.objects.get(pk=kwargs["pk"]).vendor.user == request.user:
            raise PermissionDenied()
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        return reverse_lazy("main:index")


class PosterDeleteView(VendorRequiredMixin, SubscriptionRequired, DeleteView):
    model = Poster
    template_name = "main/poster_delete.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied()
        if not Poster.objects.get(pk=kwargs["pk"]).vendor.user == request.user:
            raise PermissionDenied()
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        return reverse_lazy("main:index")


class ShopCreateView(VendorRequiredMixin, SubscriptionRequired, generic.CreateView):
    model = Shop
    template_name = "main/shop_create.html"
    form_class = ShopCreateForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Shop"
        context["vendor"] = Vendor.objects.get(user=self.request.user) if Vendor.objects.filter(user=self.request.user).exists() else None
        return context

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if not self.request.user.is_superuser:
            form.fields["vendor"].queryset = Vendor.objects.filter(user=self.request.user)
        return form

    def get_success_url(self):
        return reverse_lazy("main:shop_list")


class ShopUpdateView(VendorRequiredMixin, SubscriptionRequired, UpdateView):
    model = Shop
    template_name = "main/shop_update.html"
    form_class = ShopEditForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Shop"
        return context

    def get_initial(self):
        initial = super().get_initial()
        # Set initial values for the username and password fields
        initial["username"] = self.object.user.username
        initial["password"] = self.object.user.password
        initial["email"] = self.object.user.email
        return initial

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if not self.request.user.is_superuser:
            form.fields["vendor"].queryset = Vendor.objects.filter(user=self.request.user)
        return form

    def get_success_url(self):
        return reverse_lazy("main:shop_list")


# Superuser Required Views
class AdminIndexView(LoginRequiredMixin, SuperuserRequiredMixin, generic.ListView):
    context_object_name = "posters"
    paginate_by = 50
    template_name = "main/admin_index.html"

    def get_queryset(self):
        return Poster.objects.none()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Home"
        context["shop_count"] = Shop.objects.all().count()
        context["vendor_count"] = Vendor.objects.all().count()
        context["poster_count"] = Poster.objects.all().count()
        context["subscription_count"] = Subscription.objects.all().count()
        return context


class VendorListView(LoginRequiredMixin, SuperuserRequiredMixin, generic.ListView):
    template_name = "main/vendor_list.html"
    context_object_name = "vendors"
    paginate_by = 50

    def get_queryset(self):
        return Vendor.objects.all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Vendors"
        return context


class VendorDetailView(LoginRequiredMixin, SuperuserRequiredMixin, generic.DetailView):
    model = Vendor
    template_name = "main/vendor_detail.html"
    context_object_name = "vendor"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Vendor"
        return context


class VendorUpdateView(LoginRequiredMixin, SuperuserRequiredMixin, UpdateView):
    model = Vendor
    template_name = "main/vendor_update.html"
    form_class = VendorUpdateForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Vendor"
        return context

    def get_initial(self):
        initial = super().get_initial()
        # Set initial values for the username and password fields
        initial["username"] = self.object.user.username
        initial["password"] = self.object.user.password
        initial["email"] = self.object.user.email
        return initial

    def get_success_url(self):
        return reverse_lazy("main:vendor_list")


class VendorCreateView(LoginRequiredMixin, SuperuserRequiredMixin, generic.CreateView):
    model = Vendor
    template_name = "main/vendor_create.html"
    form_class = VendorCreateForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Vendor"
        return context


class UserListView(LoginRequiredMixin, SuperuserRequiredMixin, generic.ListView):
    template_name = "main/user_list.html"
    context_object_name = "users"
    paginate_by = 50

    def get_queryset(self):
        if self.request.user.is_superuser:
            return User.objects.all()
        elif Vendor.objects.filter(user=self.request.user).exists():
            return [shop.user for shop in Shop.objects.filter(vendor__user=self.request.user)]
        else:
            return User.objects.none()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Users"
        return context


class UserUpdateView(LoginRequiredMixin, SuperuserRequiredMixin, UpdateView):
    model = User
    template_name = "main/user_update.html"
    fields = (
        "username",
        "first_name",
        "last_name",
        "email",
        "is_active",
        "is_staff",
        "is_superuser",
    )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "User"
        return context

    def get_success_url(self):
        return reverse_lazy("main:user_list")

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if self.request.user.is_superuser is False:
            del form.fields["is_staff"]
            del form.fields["is_superuser"]
        return form


class UserCreateView(LoginRequiredMixin, SuperuserRequiredMixin, generic.CreateView):
    model = User
    template_name = "main/user_create.html"
    fields = (
        "username",
        "first_name",
        "last_name",
        "email",
        "password",
        "is_active",
        "is_staff",
        "is_superuser",
    )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "User"
        return context

    def get_success_url(self):
        return reverse_lazy("main:user_list")

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if self.request.user.is_superuser is False:
            del form.fields["is_staff"]
            del form.fields["is_superuser"]
        return form


class SubscriptionPlanUpdateView(LoginRequiredMixin, SuperuserRequiredMixin, UpdateView):
    model = SubscriptionPlan
    template_name = "main/subscriptionplan_update.html"
    fields = "__all__"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Subscription Plan"
        return context

    def get_success_url(self):
        return reverse_lazy("main:plan_list")


class SubscriptionPlanCreateView(LoginRequiredMixin, SuperuserRequiredMixin, generic.CreateView):
    model = SubscriptionPlan
    template_name = "main/subscriptionplan_create.html"
    fields = "__all__"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Subscription Plan"
        return context


class SubscriptionListView(LoginRequiredMixin, SuperuserRequiredMixin, generic.ListView):
    template_name = "main/subscription_list.html"
    context_object_name = "subscriptions"
    paginate_by = 50

    def get_queryset(self):
        return Subscription.objects.all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Subscriptions"
        return context


class CheckoutView(LoginRequiredMixin, View):
    def get(self, request, pk, *args, **kwargs):
        plan = get_object_or_404(SubscriptionPlan, pk=pk)
        currency = "INR"
        amount = float(plan.price) * 100
        razorpay_order = client.order.create({"amount": amount, "currency": currency, "payment_capture": "0"})
        razorpay_order_id = razorpay_order["id"]
        vendor = Vendor.objects.get(user=self.request.user)
        order = Order.objects.get_or_create(vendor=vendor, plan=plan, amount=amount)[0]
        order.razorpay_order_id = razorpay_order_id
        order.save()

        context = {}
        context["razorpay_order_id"] = razorpay_order_id
        context["razorpay_merchant_key"] = settings.RAZOR_PAY_KEY
        context["razorpay_amount"] = amount
        context["currency"] = currency
        context["plan"] = plan
        context["callback_url"] = reverse_lazy("main:paymenthandler", kwargs={"pk": order.pk})
        return render(request, "main/checkout.html", context=context)


@method_decorator(csrf_exempt, name="dispatch")
class CallbackView(LoginRequiredMixin, View):
    def post(self, request, pk, *args, **kwargs):
        order = get_object_or_404(Order, pk=pk)
        payment_id = request.POST.get("razorpay_payment_id", "")
        razorpay_order_id = request.POST.get("razorpay_order_id", "")
        signature = request.POST.get("razorpay_signature", "")

        params_dict = {
            "razorpay_order_id": razorpay_order_id,
            "razorpay_payment_id": payment_id,
            "razorpay_signature": signature,
        }

        # verify the payment signature.
        result = client.utility.verify_payment_signature(params_dict)

        if result:
            amount = float(order.plan.price * 100)
            client.payment.capture(payment_id, amount)

            order.razorpay_order_id = razorpay_order_id
            order.razorpay_payment_id = payment_id
            order.razorpay_signature = signature
            order.amount = amount / 100
            order.is_paid = True
            order.save()

            # create subscription
            Subscription.objects.create(vendor=order.vendor, plan=order.plan, start_date=timezone.now().date())
            return render(request, "main/paymentsuccess.html")
        else:
            return render(request, "main/paymentfail.html")

    def get(self, request, pk, *args, **kwargs):
        return render(request, "main/paymentsuccess.html")


class NotificationListView(LoginRequiredMixin, generic.ListView):
    template_name = "main/notification_list.html"
    context_object_name = "notifications"
    paginate_by = 50

    def get_queryset(self):
        if self.request.user.is_superuser:
            qs = Notification.objects.all()
        elif Vendor.objects.filter(user=self.request.user).exists():
            qs = Notification.objects.filter(vendor=Vendor.objects.get(user=self.request.user))
        elif Shop.objects.filter(user=self.request.user).exists():
            qs = Notification.objects.filter(vendor=Shop.objects.get(user=self.request.user).vendor)
        else:
            qs = Notification.objects.none()
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Notification"
        return context


class NotificationDetailView(LoginRequiredMixin, generic.DetailView):
    template_name = "main/notification_list.html"
    context_object_name = "notification"

    def get_queryset(self):
        if self.request.user.is_superuser:
            qs = Notification.objects.all()
        elif Vendor.objects.filter(user=self.request.user).exists():
            qs = Notification.objects.filter(vendor=Vendor.objects.get(user=self.request.user))
        elif Shop.objects.filter(user=self.request.user).exists():
            qs = Notification.objects.filter(vendor=Notification.objects.get(user=self.request.user).vendor)
        else:
            qs = Notification.objects.none()
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Notification"
        return context


class NotificationCreateView(VendorRequiredMixin, SubscriptionRequired, generic.CreateView):
    model = Notification
    template_name = "main/notification_create.html"
    fields = ("vendor", "title", "description")
    success_url = reverse_lazy("main:notification_list")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Create Notification"
        return context

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if not self.request.user.is_superuser:
            form.fields["vendor"].queryset = Vendor.objects.filter(user=self.request.user)
        return form


class NotificationUpdateView(VendorRequiredMixin, SubscriptionRequired, UpdateView):
    model = Notification
    template_name = "main/notification_update.html"
    fields = ("vendor", "title", "description")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_superuser:
            return super().dispatch(request, *args, **kwargs)
        if not request.user.is_staff:
            raise PermissionDenied()
        else:
            if not Notification.objects.get(pk=kwargs["pk"]).vendor.user == request.user:
                raise PermissionDenied()
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        return reverse_lazy("main:notification_list")

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if not self.request.user.is_superuser:
            form.fields["vendor"].queryset = Vendor.objects.filter(user=self.request.user)
        return form


class NotificationDeleteView(VendorRequiredMixin, SubscriptionRequired, DeleteView):
    model = Notification
    template_name = "main/notification_delete.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied()
        if not Notification.objects.get(pk=kwargs["pk"]).vendor.user == request.user:
            raise PermissionDenied()
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        return reverse_lazy("main:notification_list")


class SupportView(LoginRequiredMixin, generic.TemplateView):
    template_name = "main/support.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["shop"] = Shop.objects.filter(user=self.request.user).first()
        return context
