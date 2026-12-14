from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from . import services
from .models import User
from .phone import normalize_bd_phone


def _phone_or_error(value):
    try:
        return normalize_bd_phone(value)
    except DjangoValidationError as e:
        raise serializers.ValidationError(e.messages)


class LoginSerializer(serializers.Serializer):
    phone = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        phone = _phone_or_error(attrs["phone"])
        user = authenticate(self.context.get("request"), phone=phone, password=attrs["password"])
        if user is None or user.tenant_id is None or not user.tenant.is_active:
            raise serializers.ValidationError(_("Incorrect mobile number or password."), code="authorization")
        attrs["user"] = user
        return attrs

    @staticmethod
    def tokens_for(user):
        refresh = RefreshToken.for_user(user)
        refresh["tenant_id"] = user.tenant_id
        refresh["role"] = user.role
        return {"refresh": str(refresh), "access": str(refresh.access_token)}


class MeSerializer(serializers.ModelSerializer):
    tenant = serializers.SerializerMethodField()
    role_label = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = User
        fields = ["id", "phone", "name", "role", "role_label", "tenant"]

    def get_tenant(self, user):
        return {"id": user.tenant_id, "name": user.tenant.name}


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, trim_whitespace=False)

    class Meta:
        model = User
        fields = ["id", "phone", "name", "role", "is_active", "password", "updated_at"]
        read_only_fields = ["id", "updated_at"]

    def validate_phone(self, value):
        try:
            return services.clean_staff_phone(value, exclude_pk=getattr(self.instance, "pk", None))
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.messages)

    def validate(self, attrs):
        actor = self.context["request"].user
        try:
            if self.instance is not None:
                services.check_can_edit(actor, self.instance)
                if "is_active" in attrs:
                    services.check_set_active(actor, self.instance, attrs["is_active"])
            if "role" in attrs:
                services.check_role_change(actor, self.instance, attrs["role"])
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.messages)
        return attrs

    def validate_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.messages)
        return value

    def create(self, validated):
        if not validated.get("password"):
            raise serializers.ValidationError({"password": [_("This field is required.")]})
        tenant = self.context["request"].user.tenant
        return User.objects.create_user(tenant=tenant, **validated)

    def update(self, instance, validated):
        password = validated.pop("password", None)
        for k, v in validated.items():
            setattr(instance, k, v)
        if password:
            instance.set_password(password)
        instance.save()
        return instance
