"""
Models for the crops app.

Crop        — master list of crops supported by the SmartAgri platform.
CropStage   — growth stages for each crop (e.g. sowing, vegetative, flowering).
Product     — fertiliser/pesticide products that can be applied.
StageProduct — many-to-many link: which products apply at which stage (with dosage).
"""

from django.db import models


class Crop(models.Model):
    """
    Master record for a crop variety.
    Referenced by surveys, recommendations, and crop stages.
    """

    name = models.CharField(max_length=100, unique=True)
    local_name = models.CharField(max_length=100, blank=True, help_text="Vernacular / local name")
    season = models.CharField(
        max_length=50,
        blank=True,
        help_text="E.g. Kharif, Rabi, Zaid",
    )
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Crop"
        verbose_name_plural = "Crops"
        ordering = ["name"]

    def __str__(self):
        return self.name


class CropStage(models.Model):
    """
    A growth stage belonging to a crop (e.g. 'Vegetative', 'Flowering').
    """

    crop = models.ForeignKey(Crop, on_delete=models.CASCADE, related_name="stages")
    name = models.CharField(max_length=100)
    order = models.PositiveSmallIntegerField(default=0, help_text="Display order within the crop")
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Crop Stage"
        verbose_name_plural = "Crop Stages"
        ordering = ["crop", "order"]
        unique_together = [("crop", "name")]

    def __str__(self):
        return f"{self.crop.name} — {self.name}"


class Product(models.Model):
    """
    A fertiliser, pesticide, or other agricultural product.
    """

    class ProductType(models.TextChoices):
        FERTILISER = "fertiliser", "Fertiliser"
        PESTICIDE = "pesticide", "Pesticide"
        FUNGICIDE = "fungicide", "Fungicide"
        OTHER = "other", "Other"

    name = models.CharField(max_length=200, unique=True)
    product_type = models.CharField(
        max_length=20, choices=ProductType.choices, default=ProductType.FERTILISER
    )
    unit = models.CharField(max_length=50, blank=True, help_text="e.g. kg/ha, ml/L")
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Product"
        verbose_name_plural = "Products"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.get_product_type_display()})"


class StageProduct(models.Model):
    """
    Many-to-many link between a CropStage and a Product,
    with an optional recommended dosage.
    """

    stage = models.ForeignKey(CropStage, on_delete=models.CASCADE, related_name="stage_products")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="stage_products")
    recommended_dose = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        verbose_name = "Stage Product"
        verbose_name_plural = "Stage Products"
        unique_together = [("stage", "product")]

    def __str__(self):
        return f"{self.stage} ← {self.product}"
