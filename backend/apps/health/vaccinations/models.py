from datetime import timedelta

from django.db import models
from django.utils import timezone
from apps.herd.cattle.models import Cow
from apps.health.vaccines.models import Vaccine

class Vaccination(models.Model):
    animal = models.ForeignKey(Cow, on_delete=models.CASCADE, related_name="vaccine_applications")
    vaccine = models.ForeignKey(Vaccine, on_delete=models.CASCADE)
    vaccination_plan = models.ForeignKey('vaccination_plans.VaccinationPlan', on_delete=models.SET_NULL, null=True, blank=True, related_name='applications')
    dosage = models.DecimalField(max_digits=10, decimal_places=2)
    vaccination_date = models.DateField()
    next_vaccination_date = models.DateField(null=True, blank=True, help_text="Data da próxima dose recomendada")
    periodicity = models.IntegerField(null=True, blank=True, help_text="Periodicidade em dias")
    doses_taken = models.IntegerField(null=True, blank=True)
    total_doses = models.IntegerField(null=True, blank=True)
    vaccination_status = models.BooleanField(default=True)

    class Meta:
        db_table = "vaccine_applications"

    def __str__(self):
        return f"{self.animal.name} - {self.vaccine.name} ({self.vaccination_date})"
    
    @property
    def is_overdue(self):
        """Verifica se a próxima vacina está atrasada"""
        if not self.next_vaccination_date:
            return False
        return self.next_vaccination_date < timezone.now().date()
    
    @property
    def days_until_next(self):
        """Retorna quantidade de dias até a próxima vacinação"""
        if not self.next_vaccination_date:
            return None
        delta = (self.next_vaccination_date - timezone.now().date()).days
        return delta

    @property
    def milking_release_date(self):
        """Data de liberação para ordenha considerando o período de carência da vacina."""
        grace = getattr(self.vaccine, "grace_period_days", 0) or 0
        if not grace or not self.vaccination_date:
            return None
        return self.vaccination_date + timedelta(days=grace)

    @property
    def in_grace_period(self):
        """Indica se o animal ainda está em período de carência hoje."""
        release = self.milking_release_date
        if not release:
            return False
        return timezone.localdate() < release