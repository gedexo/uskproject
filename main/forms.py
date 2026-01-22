from django import forms
from django.contrib.auth.models import User

from .models import Shop, Vendor


class VendorCreateForm(forms.ModelForm):
    username = forms.CharField(max_length=200, label="Username")
    password = forms.CharField(widget=forms.PasswordInput(), max_length=200, label="Password")
    email = forms.EmailField(max_length=200, label="Email")

    class Meta:
        model = Vendor
        fields = ("name", "logo", "favicon", "address", "phone")

    def clean_username(self):
        username = self.cleaned_data.get("username")
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("Username is already taken.")
        return username

    def save(self, commit=True):
        vendor = super().save(commit=False)
        username = self.cleaned_data.get("username")
        password = self.cleaned_data.get("password")
        email = self.cleaned_data.get("email")
        if not vendor.user:
            vendor.user = User.objects.create_user(username=username, password=password, email=email, is_staff=True)
        if commit:
            vendor.save()
        return vendor


class VendorUpdateForm(forms.ModelForm):
    username = forms.CharField(max_length=200, label="Username", required=False)
    email = forms.EmailField(max_length=200, label="Email", required=False)
    password = forms.CharField(widget=forms.PasswordInput(), max_length=200, label="Password", required=False)

    class Meta:
        model = Vendor
        fields = ("name", "logo", "favicon", "address", "phone")

    def clean_username(self):
        username = self.cleaned_data.get("username")
        if username and User.objects.exclude(pk=self.instance.user.pk).filter(username=username).exists():
            raise forms.ValidationError("Username is already taken.")
        return username

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if email and User.objects.exclude(pk=self.instance.user.pk).filter(email=email).exists():
            raise forms.ValidationError("Email is already in use.")
        return email

    def save(self, commit=True):
        vendor = super().save(commit=False)

        username = self.cleaned_data.get("username")
        email = self.cleaned_data.get("email")
        password = self.cleaned_data.get("password")

        if username:
            vendor.user.username = username
        if email:
            vendor.user.email = email
        if password:
            vendor.user.set_password(password)

        if commit:
            vendor.save()
            vendor.user.save()

        return vendor


class ShopCreateForm(forms.ModelForm):
    username = forms.CharField(max_length=200, label="Username")
    password = forms.CharField(widget=forms.PasswordInput(), max_length=200, label="Password")
    email = forms.EmailField(max_length=200, label="Email")

    class Meta:
        model = Shop
        fields = (
            "name",
            "vendor",
            "address",
            "phone",
            "watermark_text",
            "watermark_image",
            "admin_watermark_image",
            "ad_image",
            "expiry_date",
        )

    def clean_username(self):
        username = self.cleaned_data.get("username")
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("Username is already taken.")
        return username

    def save(self, commit=True):
        vendor = super().save(commit=False)
        username = self.cleaned_data.get("username")
        password = self.cleaned_data.get("password")
        email = self.cleaned_data.get("email")
        if not vendor.user:
            vendor.user = User.objects.create_user(username=username, password=password, email=email, is_staff=False)
        if commit:
            vendor.save()
        return vendor


class VendorEditForm(forms.ModelForm):
    class Meta:
        model = Vendor
        fields = ("name", "logo", "favicon", "address", "phone")


class ShopEditForm(forms.ModelForm):
    username = forms.CharField(max_length=200, label="Username", required=False)
    email = forms.EmailField(max_length=200, label="Email", required=False)
    password = forms.CharField(widget=forms.PasswordInput(), max_length=200, label="Password", required=False)

    class Meta:
        model = Shop
        fields = (
            "name",
            "vendor",
            "address",
            "phone",
            "watermark_text",
            "watermark_image",
            "admin_watermark_image",
            "ad_image",
            "is_blocked",
            "expiry_date",
        )

    def clean_username(self):
        username = self.cleaned_data.get("username")
        if username and User.objects.exclude(pk=self.instance.user.pk).filter(username=username).exists():
            raise forms.ValidationError("Username is already taken.")
        return username

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if email and User.objects.exclude(pk=self.instance.user.pk).filter(email=email).exists():
            raise forms.ValidationError("Email is already in use.")
        return email

    def save(self, commit=True):
        shop = super().save(commit=False)

        username = self.cleaned_data.get("username")
        email = self.cleaned_data.get("email")
        password = self.cleaned_data.get("password")

        if username:
            shop.user.username = username
        if email:
            shop.user.email = email
        if password:
            shop.user.set_password(password)

        if commit:
            shop.save()
            shop.user.save()

        return shop


class SelfShopEditForm(forms.ModelForm):
    class Meta:
        model = Shop
        fields = (
            "name",
            # "vendor",
            "address",
            "phone",
            "watermark_text",
            "watermark_image",
        )
