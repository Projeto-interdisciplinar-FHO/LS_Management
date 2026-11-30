from datetime import timedelta

from rest_framework import serializers

from apps.health.animal_health.models import AnimalHealth, VeterinaryOccurrence
from apps.health.vaccination_groups.models import VaccinationGroup
from apps.health.vaccination_plans.models import VaccinationPlan
from apps.health.vaccinations.models import Vaccination
from apps.health.vaccines.models import Vaccine
from apps.herd.breeds.models import Breed
from apps.herd.cattle.models import Bull, CattleClass, Cow
from apps.herd.quadrants.models import Quadrant
from apps.movements.animal_movements.models import AnimalMovement
from apps.movements.movement_types.models import MovementType
from apps.nutrition.feeding_plans.models import FeedingPlan
from apps.nutrition.feedings.models import Feeding
from apps.nutrition.foods.models import Food
from apps.production.milk_production_history.models import Milking
from apps.production.weight_history.models import WeightHistory
from apps.reproduction.models import Birth, BirthOccurrence, Insemination


class ModelSerializer(serializers.ModelSerializer):
    class Meta:
        fields = "__all__"


class BreedSerializer(ModelSerializer):
    class Meta(ModelSerializer.Meta):
        model = Breed


class QuadrantSerializer(ModelSerializer):
    class Meta(ModelSerializer.Meta):
        model = Quadrant


class CattleClassSerializer(ModelSerializer):
    class Meta(ModelSerializer.Meta):
        model = CattleClass


class BullSerializer(ModelSerializer):
    class Meta(ModelSerializer.Meta):
        model = Bull


class CowSerializer(ModelSerializer):
    class Meta(ModelSerializer.Meta):
        model = Cow


class MovementTypeSerializer(ModelSerializer):
    class Meta(ModelSerializer.Meta):
        model = MovementType


class AnimalMovementSerializer(ModelSerializer):
    class Meta(ModelSerializer.Meta):
        model = AnimalMovement


class BirthOccurrenceSerializer(ModelSerializer):
    class Meta(ModelSerializer.Meta):
        model = BirthOccurrence


class InseminationSerializer(ModelSerializer):
    mother_name = serializers.CharField(source="mother.name", read_only=True)
    father_name = serializers.CharField(source="father.name", read_only=True)
    expected_calving_date = serializers.SerializerMethodField()
    suggested_drying_date = serializers.SerializerMethodField()

    class Meta(ModelSerializer.Meta):
        model = Insemination

    def get_expected_calving_date(self, obj):
        if obj.pregnancy_status != "pregnant" or not obj.date:
            return None
        return (obj.date + timedelta(days=283)).isoformat()

    def get_suggested_drying_date(self, obj):
        if obj.pregnancy_status != "pregnant" or not obj.date:
            return None
        # Secagem recomendada ~60 dias antes do parto previsto (223 dias pós-IA)
        return (obj.date + timedelta(days=223)).isoformat()

    def validate(self, attrs):
        mother = attrs.get("mother") or getattr(self.instance, "mother", None)
        father = attrs.get("father") or getattr(self.instance, "father", None)
        insem_date = attrs.get("date") or getattr(self.instance, "date", None)
        pregnancy_status = attrs.get(
            "pregnancy_status",
            getattr(self.instance, "pregnancy_status", "pending"),
        )
        drying_date = attrs.get("drying_date", getattr(self.instance, "drying_date", None))
        dry_off_completed = attrs.get(
            "dry_off_completed",
            getattr(self.instance, "dry_off_completed", False),
        )

        # Regra TAP: elegibilidade a partir de 13 meses (395 dias) quando há data de nascimento
        if self.instance is None and mother and mother.birth and mother.birth.date and insem_date:
            age_days = (insem_date - mother.birth.date).days
            if age_days < 395:
                meses = max(0, age_days // 30)
                raise serializers.ValidationError({
                    "mother": (
                        f"A matriz {mother.name} (#{mother.register_number}) possui {meses} mês(es) "
                        "e precisa ter ao menos 13 meses de idade para reprodução."
                    )
                })

        # Regra TAP: bloqueio de parentesco direto (touro = pai da matriz)
        if self.instance is None and mother and father and mother.birth:
            mother_father_id = mother.birth.father_id or (
                mother.birth.insemination.father_id if mother.birth.insemination else None
            )
            if mother_father_id and mother_father_id == father.id:
                raise serializers.ValidationError({
                    "father": (
                        f"Cruzamento bloqueado por parentesco direto: o touro {father.name} "
                        f"é pai da matriz {mother.name}."
                    )
                })

        # Regra TAP: secagem apenas para fêmeas com prenhez confirmada
        if (drying_date or dry_off_completed) and pregnancy_status != "pregnant":
            raise serializers.ValidationError({
                "drying_date": "O controle de secagem só pode ser registrado para fêmeas com prenhez confirmada."
            })

        return attrs


class BirthSerializer(ModelSerializer):
    occurrence_description = serializers.CharField(source="occurrence.description", read_only=True)
    resolved_mother_name = serializers.SerializerMethodField()
    resolved_father_name = serializers.SerializerMethodField()

    class Meta(ModelSerializer.Meta):
        model = Birth

    def get_resolved_mother_name(self, obj):
        if obj.mother:
            return obj.mother.name
        if obj.insemination and obj.insemination.mother:
            return obj.insemination.mother.name
        return None

    def get_resolved_father_name(self, obj):
        if obj.father:
            return obj.father.name
        if obj.insemination and obj.insemination.father:
            return obj.insemination.father.name
        return None

    def validate_ecc(self, value):
        if value is not None and (value < 1 or value > 5):
            raise serializers.ValidationError("O ECC deve estar entre 1,0 e 5,0.")
        return value


class VaccineSerializer(ModelSerializer):
    class Meta(ModelSerializer.Meta):
        model = Vaccine


class VaccinationGroupSerializer(ModelSerializer):
    class Meta(ModelSerializer.Meta):
        model = VaccinationGroup


class VaccinationPlanSerializer(ModelSerializer):
    class Meta(ModelSerializer.Meta):
        model = VaccinationPlan


class VaccinationSerializer(ModelSerializer):
    vaccine_name = serializers.CharField(source="vaccine.name", read_only=True)
    animal_name = serializers.CharField(source="animal.name", read_only=True)
    grace_period_days = serializers.IntegerField(source="vaccine.grace_period_days", read_only=True)
    milking_release_date = serializers.DateField(read_only=True)
    in_grace_period = serializers.BooleanField(read_only=True)
    is_overdue = serializers.BooleanField(read_only=True)
    days_until_next = serializers.IntegerField(read_only=True)

    class Meta(ModelSerializer.Meta):
        model = Vaccination


class VeterinaryOccurrenceSerializer(ModelSerializer):
    class Meta(ModelSerializer.Meta):
        model = VeterinaryOccurrence


class AnimalHealthSerializer(ModelSerializer):
    animal_name = serializers.CharField(source="animal.name", read_only=True)
    animal_register = serializers.IntegerField(source="animal.register_number", read_only=True)
    occurrence_description = serializers.CharField(source="occurrence.description", read_only=True)
    consultation_reason = serializers.CharField(required=False, allow_blank=True)

    class Meta(ModelSerializer.Meta):
        model = AnimalHealth

    def validate(self, attrs):
        occurrence = attrs.get("occurrence") or getattr(self.instance, "occurrence", None)
        reason = (attrs.get("consultation_reason") or "").strip()
        if not reason and occurrence:
            attrs["consultation_reason"] = occurrence.description
        elif not reason and self.instance is None:
            raise serializers.ValidationError({
                "consultation_reason": "Informe o motivo da consulta ou selecione uma ocorrência predefinida."
            })
        return attrs


class FoodSerializer(ModelSerializer):
    class Meta(ModelSerializer.Meta):
        model = Food


class FeedingSerializer(ModelSerializer):
    class Meta(ModelSerializer.Meta):
        model = Feeding


class FeedingPlanSerializer(ModelSerializer):
    class Meta(ModelSerializer.Meta):
        model = FeedingPlan


class MilkingSerializer(ModelSerializer):
    quadrant_name = serializers.CharField(source="quadrant.name", read_only=True)

    class Meta(ModelSerializer.Meta):
        model = Milking

    def validate(self, attrs):
        animal = attrs.get("animal") or getattr(self.instance, "animal", None)
        production_date = attrs.get("production_date") or getattr(self.instance, "production_date", None)
        start_time = attrs.get("start_time", getattr(self.instance, "start_time", None))
        end_time = attrs.get("end_time", getattr(self.instance, "end_time", None))

        if start_time and end_time and end_time <= start_time:
            raise serializers.ValidationError({
                "end_time": "O horário de término deve ser posterior ao horário de início."
            })

        # Regra TAP (RN-05 / RF-17): bloqueio de ordenha durante período de carência vacinal
        if animal and production_date:
            aplicacoes = (
                Vaccination.objects.select_related("vaccine")
                .filter(
                    animal=animal,
                    vaccine__grace_period_days__gt=0,
                    vaccination_date__lte=production_date,
                )
                .order_by("-vaccination_date")
            )
            for vac in aplicacoes:
                release_date = vac.vaccination_date + timedelta(days=vac.vaccine.grace_period_days)
                if production_date < release_date:
                    raise serializers.ValidationError({
                        "animal": (
                            f"Ordenha bloqueada: {animal.name} (#{animal.register_number}) está em período de "
                            f"carência da vacina '{vac.vaccine.name}'. Liberação prevista em "
                            f"{release_date.strftime('%d/%m/%Y')}."
                        )
                    })

        return attrs


class WeightHistorySerializer(ModelSerializer):
    class Meta(ModelSerializer.Meta):
        model = WeightHistory
