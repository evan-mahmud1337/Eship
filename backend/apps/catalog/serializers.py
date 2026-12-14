from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from . import services
from .models import Principal


class PrincipalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Principal
        fields = ["id", "name", "is_active", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_name(self, value):
        try:
            return services.clean_principal_name(value, exclude_pk=getattr(self.instance, "pk", None))
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.messages)

    def create(self, validated):
        return services.save_principal(**validated)

    def update(self, instance, validated):
        return services.save_principal(
            name=validated.get("name", instance.name),
            is_active=validated.get("is_active", instance.is_active),
            instance=instance,
        )
