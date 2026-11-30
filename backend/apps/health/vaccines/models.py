from django.db import models

class Vaccine(models.Model):
    name = models.CharField(max_length=45)
    grace_period_days = models.PositiveIntegerField(
        default=0,
        help_text="Período de carência em dias após a aplicação antes da liberação para ordenha",
    )

    def __str__(self):
        return self.name