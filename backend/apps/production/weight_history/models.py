from django.db import models
from apps.herd.cattle.models import Cow

class WeightHistory(models.Model):
    MILESTONE_CHOICES = [
        ("d30", "30 dias"),
        ("d60", "60 dias"),
        ("desmame", "Desmame"),
        ("acompanhamento", "Acompanhamento"),
    ]

    animal = models.ForeignKey(Cow, on_delete=models.CASCADE, related_name="weight_history")
    weight = models.DecimalField(max_digits=10, decimal_places=2)
    weighing_date = models.DateField()
    milestone = models.CharField(max_length=20, choices=MILESTONE_CHOICES, default="acompanhamento")
