from rest_framework import serializers

from .models import Crop, CropStage, Product, StageProduct


class CropSerializer(serializers.ModelSerializer):
    class Meta:
        model = Crop
        fields = [
            "id",
            "name",
            "local_name",
            "season",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class CropStageSerializer(serializers.ModelSerializer):
    class Meta:
        model = CropStage
        fields = [
            "id",
            "crop",
            "name",
            "order",
            "description",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "product_type",
            "unit",
            "description",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class StageProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = StageProduct
        fields = [
            "id",
            "stage",
            "product",
            "recommended_dose",
            "notes",
        ]
        read_only_fields = ["id"]
