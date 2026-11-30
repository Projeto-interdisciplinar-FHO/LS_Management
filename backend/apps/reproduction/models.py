from django.db import models

from apps.herd.cattle.models import Bull, Cow


class BirthOccurrence(models.Model):
    description = models.CharField(max_length=255)

    class Meta:
        db_table = "birth_occurrences"
        ordering = ["description"]

    def __str__(self):
        return self.description


class Insemination(models.Model):
    METHOD_CHOICES = [
        ("IA", "Inseminação Artificial"),
        ("TE", "Transplante de Embrião"),
    ]
    PREGNANCY_STATUS_CHOICES = [
        ("pending", "Aguardando diagnóstico"),
        ("pregnant", "Prenha"),
        ("empty", "Vazia"),
    ]

    mother = models.ForeignKey(Cow, on_delete=models.PROTECT, related_name="inseminations")
    father = models.ForeignKey(Bull, on_delete=models.PROTECT, related_name="inseminations")
    date = models.DateField()
    method = models.CharField(max_length=10, choices=METHOD_CHOICES, default="IA")
    pregnancy_status = models.CharField(
        max_length=20,
        choices=PREGNANCY_STATUS_CHOICES,
        default="pending",
    )
    diagnosis_date = models.DateField(null=True, blank=True)
    drying_date = models.DateField(null=True, blank=True)
    dry_off_completed = models.BooleanField(default=False)
    notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "inseminations"
        ordering = ["-date"]


class Birth(models.Model):
    insemination = models.ForeignKey(
        Insemination,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="births",
    )
    mother = models.ForeignKey(
        Cow,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="direct_births",
    )
    father = models.ForeignKey(
        Bull,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="direct_births",
    )
    occurrence = models.ForeignKey(
        BirthOccurrence,
        on_delete=models.PROTECT,
        related_name="births",
    )
    date = models.DateField()
    weight = models.DecimalField(max_digits=8, decimal_places=2)
    ecc = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        null=True,
        blank=True,
        help_text="Escore de Condição Corporal no parto (1.0 a 5.0)",
    )

    class Meta:
        db_table = "births"
        ordering = ["-date"]
