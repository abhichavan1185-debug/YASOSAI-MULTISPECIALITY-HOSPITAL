from rest_framework import serializers


class BaseModelSerializer(serializers.ModelSerializer):
    """Adds a human readable `_label` and `<fk>_label` for every foreign key."""

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["_label"] = str(instance)
        for name, field in self.fields.items():
            if isinstance(field, serializers.PrimaryKeyRelatedField) and data.get(name) is not None:
                related = getattr(instance, name, None)
                data[f"{name}_label"] = str(related) if related is not None else None
        return data
