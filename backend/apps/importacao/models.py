from django.db import models


class GenealogicalAnimal(models.Model):
    SEX_CHOICES = [
        ("M", "Macho"),
        ("F", "Fêmea"),
    ]

    register_number = models.IntegerField(unique=True)
    sex = models.CharField(max_length=1, choices=SEX_CHOICES)

    class Meta:
        db_table = "genealogical_animals"
        ordering = ["register_number"]

    def __str__(self):
        return f"{self.register_number} ({self.get_sex_display()})"
