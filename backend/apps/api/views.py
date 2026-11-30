from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.health.animal_health.models import AnimalHealth, VeterinaryOccurrence
from apps.health.vaccination_groups.models import VaccinationGroup
from apps.health.vaccination_plans.models import VaccinationPlan
from apps.health.vaccinations.models import Vaccination
from apps.health.vaccines.models import Vaccine
from apps.herd.breeds.models import Breed
from apps.herd.cattle.exports import AnimalExportMixin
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

from .serializers import (
    AnimalHealthSerializer, AnimalMovementSerializer, BirthOccurrenceSerializer,
    BirthSerializer, BreedSerializer, BullSerializer, CattleClassSerializer,
    CowSerializer, FeedingPlanSerializer, FeedingSerializer, FoodSerializer,
    InseminationSerializer, MilkingSerializer, MovementTypeSerializer,
    QuadrantSerializer, VaccinationGroupSerializer, VaccinationPlanSerializer,
    VaccinationSerializer, VaccineSerializer, VeterinaryOccurrenceSerializer,
    WeightHistorySerializer,
)


class QuerysetViewSet(viewsets.ModelViewSet):
    """ModelViewSet com filtro opcional por `?animal_id=`.

    Compara com `attname` (ex.: `animal_id`), não com `name` (`animal`):
    antes a comparação usava `name`, o filtro nunca casava e a API devolvia
    os registros de todos os animais.
    """

    filter_field = "animal_id"

    def get_queryset(self):
        queryset = super().get_queryset()
        value = self.request.query_params.get(self.filter_field)
        if value and self.filter_field in {field.attname for field in queryset.model._meta.concrete_fields}:
            queryset = queryset.filter(**{self.filter_field: value})
        return queryset

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "Não é possível excluir este registro porque existem outros dados vinculados a ele."},
                status=status.HTTP_409_CONFLICT,
            )


class BreedViewSet(QuerysetViewSet):
    queryset = Breed.objects.all()
    serializer_class = BreedSerializer


class QuadrantViewSet(QuerysetViewSet):
    queryset = Quadrant.objects.all()
    serializer_class = QuadrantSerializer


class CattleClassViewSet(QuerysetViewSet):
    queryset = CattleClass.objects.all()
    serializer_class = CattleClassSerializer


class BullViewSet(QuerysetViewSet):
    queryset = Bull.objects.all()
    serializer_class = BullSerializer

    def perform_destroy(self, instance):
        with transaction.atomic():
            Insemination.objects.filter(father=instance).delete()
            instance.delete()


class CowViewSet(AnimalExportMixin, QuerysetViewSet):
    queryset = Cow.objects.all()
    serializer_class = CowSerializer

    def perform_destroy(self, instance):
        with transaction.atomic():
            VaccinationPlan.objects.filter(vaccination_group__animal=instance).delete()
            Insemination.objects.filter(mother=instance).delete()
            instance.delete()

    @action(detail=True, methods=["get"], url_path="genealogy")
    def genealogy(self, request, pk=None):
        """Retorna a árvore genealógica do animal até 3 gerações (pais, avós e bisavós)."""
        cow = self.get_object()

        def serialize_bull(bull):
            if not bull:
                return None
            return {
                "id": bull.id,
                "type": "bull",
                "name": bull.name,
                "register_number": bull.register_number,
                "breed": bull.breed.name if bull.breed_id else None,
                "mother": None,
                "father": None,
            }

        def serialize_cow_tree(animal, depth=0, visited=None):
            if not animal:
                return None
            visited = set(visited or set())
            node = {
                "id": animal.id,
                "type": "cow",
                "name": animal.name,
                "register_number": animal.register_number,
                "breed": animal.breed.name if animal.breed_id else None,
                "birth_date": animal.birth.date.isoformat() if animal.birth_id and animal.birth.date else None,
                "birth_weight": float(animal.birth.weight) if animal.birth_id and animal.birth.weight is not None else None,
                "birth_ecc": float(animal.birth.ecc) if animal.birth_id and animal.birth.ecc is not None else None,
                "mother": None,
                "father": None,
            }
            if depth >= 3 or animal.id in visited or not animal.birth_id:
                return node

            visited.add(animal.id)
            birth = (
                Birth.objects.select_related(
                    "mother__breed",
                    "mother__birth",
                    "father__breed",
                    "insemination__mother__breed",
                    "insemination__mother__birth",
                    "insemination__father__breed",
                )
                .filter(pk=animal.birth_id)
                .first()
            )
            if not birth:
                return node

            mother_obj = birth.mother or (birth.insemination.mother if birth.insemination_id else None)
            father_obj = birth.father or (birth.insemination.father if birth.insemination_id else None)
            node["mother"] = serialize_cow_tree(mother_obj, depth + 1, visited)
            node["father"] = serialize_bull(father_obj)
            return node

        return Response(serialize_cow_tree(cow, depth=0))


class MovementTypeViewSet(QuerysetViewSet):
    queryset = MovementType.objects.all()
    serializer_class = MovementTypeSerializer


class AnimalMovementViewSet(QuerysetViewSet):
    queryset = AnimalMovement.objects.select_related("animal", "quadrant", "movement_type")
    serializer_class = AnimalMovementSerializer


class BirthOccurrenceViewSet(QuerysetViewSet):
    queryset = BirthOccurrence.objects.all()
    serializer_class = BirthOccurrenceSerializer


class InseminationViewSet(QuerysetViewSet):
    queryset = Insemination.objects.select_related("mother", "father")
    serializer_class = InseminationSerializer


class BirthViewSet(QuerysetViewSet):
    queryset = Birth.objects.select_related("occurrence", "insemination", "mother", "father")
    serializer_class = BirthSerializer


class VaccineViewSet(QuerysetViewSet):
    queryset = Vaccine.objects.all()
    serializer_class = VaccineSerializer


class VaccinationGroupViewSet(QuerysetViewSet):
    queryset = VaccinationGroup.objects.select_related("animal")
    serializer_class = VaccinationGroupSerializer


class VaccinationPlanViewSet(QuerysetViewSet):
    queryset = VaccinationPlan.objects.select_related("vaccine", "vaccination_group")
    serializer_class = VaccinationPlanSerializer


class VaccinationViewSet(QuerysetViewSet):
    queryset = Vaccination.objects.select_related("animal", "vaccine")
    serializer_class = VaccinationSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.query_params.get("upcoming") == "true":
            queryset = queryset.filter(next_vaccination_date__gte=timezone.localdate())
        return queryset


class VeterinaryOccurrenceViewSet(QuerysetViewSet):
    queryset = VeterinaryOccurrence.objects.all()
    serializer_class = VeterinaryOccurrenceSerializer


class AnimalHealthViewSet(QuerysetViewSet):
    queryset = AnimalHealth.objects.select_related("animal", "occurrence")
    serializer_class = AnimalHealthSerializer


class FoodViewSet(QuerysetViewSet):
    queryset = Food.objects.all()
    serializer_class = FoodSerializer


class FeedingViewSet(QuerysetViewSet):
    queryset = Feeding.objects.select_related("animal", "food")
    serializer_class = FeedingSerializer


class FeedingPlanViewSet(QuerysetViewSet):
    queryset = FeedingPlan.objects.select_related("animal_class", "food")
    serializer_class = FeedingPlanSerializer


class MilkingViewSet(QuerysetViewSet):
    queryset = Milking.objects.select_related("animal", "quadrant")
    serializer_class = MilkingSerializer


class WeightHistoryViewSet(QuerysetViewSet):
    queryset = WeightHistory.objects.select_related("animal")
    serializer_class = WeightHistorySerializer
