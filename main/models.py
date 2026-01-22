from datetime import timedelta

from django.contrib.auth.models import User
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Vendor(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        limit_choices_to={"is_staff": True},
        blank=True,
        null=True,
    )
    name = models.CharField(max_length=200)
    logo = models.ImageField(upload_to="vendor_logos")
    favicon = models.ImageField(upload_to="favicons", blank=True, null=True)
    address = models.TextField()
    phone = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_blocked = models.BooleanField(default=False)

    class Meta:
        ordering = ("name",)
        verbose_name_plural = "Vendors"

    def get_shops(self):
        return Shop.objects.filter(vendor=self)

    def get_posters(self):
        return Poster.objects.filter(vendor=self)

    def get_subscriptions(self):
        return Subscription.objects.filter(vendor=self)

    def active_subscriptions(self):
        return Subscription.objects.filter(vendor=self).filter(start_date__lte=timezone.now().date(), end_date__gte=timezone.now().date())

    def active_subscription_count(self):
        return self.active_subscriptions().count()

    def active_subscription_expiries(self):
        expiries = [str(subscription.expiring_in()) for subscription in self.active_subscriptions()]
        return ", ".join(expiries)

    def shop_count(self):
        return self.get_shops().count()

    def poster_count(self):
        return self.get_posters().count()

    def subscription_count(self):
        return self.get_subscriptions().count()

    def get_absolute_url(self):
        return reverse("main:vendor_detail", kwargs={"pk": self.pk})

    def __str__(self):
        return self.name


class Shop(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        limit_choices_to={"is_staff": False},
        blank=True,
        null=True,
    )
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    address = models.TextField()
    phone = models.CharField(max_length=200)
    watermark_text = models.CharField(max_length=200, default="@shopname")
    watermark_image = models.ImageField(upload_to="watermark_images", blank=True, null=True)
    admin_watermark_image = models.ImageField(upload_to="vender_watermark_images", blank=True, null=True)
    ad_image = models.ImageField(upload_to="attribute_images")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_blocked = models.BooleanField(default=False)
    expiry_date = models.DateField()

    class Meta:
        ordering = ("name",)
        verbose_name_plural = "Shops"

    def get_absolute_url(self):
        return reverse("main:shop_detail", kwargs={"pk": self.pk})

    def __str__(self):
        return self.name


class Poster(models.Model):
    SIZE_CHOICES = (
        ("1_1", "1:1 (Square/Instagram Post)"),
        ("9_16", "(Vertical/Instagram Story)"),
        ("4_5", "4:5 (Portrait/Instagram Post)"),
    )
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    link = models.URLField(max_length=200, blank=True, null=True)
    image = models.ImageField(upload_to="posters")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    aspect_ratio = models.CharField(max_length=120, choices=SIZE_CHOICES, default="1_1")

    class Meta:
        ordering = ("created_at",)
        verbose_name_plural = "Posters"

    def get_edit_url(self):
        return reverse("main:poster_edit", kwargs={"pk": self.pk})

    def get_delete_url(self):
        return reverse("main:poster_delete", kwargs={"pk": self.pk})

    def __str__(self):
        return self.title


class SubscriptionPlan(models.Model):
    name = models.CharField(max_length=200)
    shop_count = models.IntegerField("Maximum Shops", default=1)
    posters_count = models.IntegerField("Maximum Posters", default=1)
    validity = models.IntegerField("Plan Validity", default=1, help_text="In Days")
    price = models.DecimalField(decimal_places=2, max_digits=10, help_text="In rupees")
    is_customized = models.BooleanField(default=False)

    class Meta:
        ordering = ("shop_count",)
        verbose_name_plural = "Subscription Plans"

    def get_absolute_url(self):
        return reverse("main:plan_detail", kwargs={"pk": self.pk})

    def __str__(self):
        return self.name


class Subscription(models.Model):
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE)
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True)

    class Meta:
        ordering = ("vendor",)
        verbose_name_plural = "Subscriptions"

    def __str__(self):
        return self.vendor.name

    def plan_duration(self):
        return self.end_date - self.start_date

    def save(self, *args, **kwargs):
        self.end_date = self.start_date + timedelta(days=self.plan.validity)
        super().save(*args, **kwargs)

    def expiring_in(self):
        time_difference = self.end_date - timezone.now().date() + timedelta(days=1)
        days_remaining = time_difference.days
        return f"{days_remaining} Days" if days_remaining > 0 else "Expired"

    def is_active(self):
        return self.end_date >= timezone.now().date() and self.start_date <= timezone.now().date()


class Order(models.Model):
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE)
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    razorpay_payment_id = models.CharField(max_length=200, blank=True, null=True)
    razorpay_order_id = models.CharField(max_length=200, blank=True, null=True)
    razorpay_signature = models.CharField(max_length=200, blank=True, null=True)
    amount = models.DecimalField(decimal_places=2, max_digits=10, help_text="In rupees")
    is_paid = models.BooleanField(default=False)

    def __str__(self):
        return str(self.vendor)


class Notification(models.Model):
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.CharField(max_length=200, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("title",)
        verbose_name_plural = "Notifications"

    def get_edit_url(self):
        return reverse("main:notification_edit", kwargs={"pk": self.pk})

    def get_delete_url(self):
        return reverse("main:notification_delete", kwargs={"pk": self.pk})

    def __str__(self):
        return self.title
