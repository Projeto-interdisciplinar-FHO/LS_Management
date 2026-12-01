from django.db import models

from apps.herd.breeds.models import Breed
from apps.herd.quadrants.models import Quadrant


class CattleClass(models.Model):
    name = models.CharField(max_length=50)

    class Meta:
        db_table = "classes"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Bull(models.Model):
    name = models.CharField(max_length=100)
    breed = models.ForeignKey(Breed, on_delete=models.PROTECT, related_name="bulls")
    register_number = models.IntegerField(unique=True)
    active = models.BooleanField(default=True)
    # Genealogia opcional até 3º grau (números de brinco)
    brinco_pai = models.IntegerField(null=True, blank=True)
    brinco_mae = models.IntegerField(null=True, blank=True)
    brinco_avo_paterno = models.IntegerField(null=True, blank=True)
    brinco_avo_paterna = models.IntegerField(null=True, blank=True)
    brinco_avo_materno = models.IntegerField(null=True, blank=True)
    brinco_avo_materna = models.IntegerField(null=True, blank=True)
    brinco_bisavo_pai_avo_paterno = models.IntegerField(null=True, blank=True)
    brinco_bisavo_mae_avo_paterno = models.IntegerField(null=True, blank=True)
    brinco_bisavo_pai_avo_paterna = models.IntegerField(null=True, blank=True)
    brinco_bisavo_mae_avo_paterna = models.IntegerField(null=True, blank=True)
    brinco_bisavo_pai_avo_materno = models.IntegerField(null=True, blank=True)
    brinco_bisavo_mae_avo_materno = models.IntegerField(null=True, blank=True)
    brinco_bisavo_pai_avo_materna = models.IntegerField(null=True, blank=True)
    brinco_bisavo_mae_avo_materna = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = "bulls"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Cow(models.Model):
    # Campos de genealogia opcional até 3º grau (números de brinco)
    brinco_pai = models.IntegerField(null=True, blank=True)
    brinco_mae = models.IntegerField(null=True, blank=True)
    brinco_avo_paterno = models.IntegerField(null=True, blank=True)
    brinco_avo_paterna = models.IntegerField(null=True, blank=True)
    brinco_avo_materno = models.IntegerField(null=True, blank=True)
    brinco_avo_materna = models.IntegerField(null=True, blank=True)
    brinco_bisavo_pai_avo_paterno = models.IntegerField(null=True, blank=True)
    brinco_bisavo_mae_avo_paterno = models.IntegerField(null=True, blank=True)
    brinco_bisavo_pai_avo_paterna = models.IntegerField(null=True, blank=True)
    brinco_bisavo_mae_avo_paterna = models.IntegerField(null=True, blank=True)
    brinco_bisavo_pai_avo_materno = models.IntegerField(null=True, blank=True)
    brinco_bisavo_mae_avo_materno = models.IntegerField(null=True, blank=True)
    brinco_bisavo_pai_avo_materna = models.IntegerField(null=True, blank=True)
    brinco_bisavo_mae_avo_materna = models.IntegerField(null=True, blank=True)
    STATUS_CHOICES = [
        ("active", "Active"),
        ("inactive", "Inactive"),
        ("sold", "Sold"),
        ("deceased", "Deceased"),
    ]

    name = models.CharField(max_length=100)
    breed = models.ForeignKey(Breed, on_delete=models.PROTECT, related_name="cows")
    register_number = models.IntegerField(unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")
    score = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    reproductive_status = models.BooleanField(default=True)
    birth = models.ForeignKey(
        "reproduction.Birth",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="calves",
    )

    class Meta:
        db_table = "cows"
        ordering = ["name"]

    def __str__(self):
        return self.name
