from datetime import date
from decimal import Decimal
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from openpyxl import Workbook, load_workbook
from rest_framework.test import APIClient

from apps.herd.breeds.models import Breed
from apps.herd.cattle.models import Bull, Cow
from apps.herd.quadrants.models import Quadrant
from apps.importacao.excel_utils import CAMPOS_GENEALOGIA, parse_decimal, parse_inteiro
from apps.importacao.bois import CAMPOS_BOI
from apps.importacao.genealogia import SEXO_POR_CAMPO_GENEALOGIA
from apps.importacao.models import GenealogicalAnimal
from apps.importacao.vacas import CAMPOS_VACA
from apps.movements.animal_movements.models import AnimalMovement
from apps.movements.movement_types.models import MovementType
from apps.production.milk_production_history.models import Milking
from apps.production.weight_history.models import WeightHistory
from apps.reproduction.models import Birth, BirthOccurrence


def planilha(cabecalhos, *linhas):
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(cabecalhos)
    for linha in linhas:
        sheet.append(linha)
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


class ImportacaoTransacionalTests(TestCase):
    def setUp(self):
        admin = get_user_model().objects.create_superuser(
            username="import-test",
            email="import@example.test",
            password="test-password",
        )
        self.client = APIClient()
        self.client.force_authenticate(admin)
        self.breed = Breed.objects.create(name="Holandesa")
        self.cow = Cow.objects.create(
            name="Vaca existente",
            breed=self.breed,
            register_number=910001,
        )

    def arquivo(self, nome, cabecalhos, *linhas):
        return SimpleUploadedFile(
            nome,
            planilha(cabecalhos, *linhas),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    def test_import_templates_have_optional_genealogy_and_correct_cattle_fields(self):
        response_vacas = self.client.get("/importacao/vacas/")
        response_bois = self.client.get("/importacao/bois/")
        self.assertEqual(response_vacas.status_code, 200)
        self.assertEqual(response_bois.status_code, 200)

        workbook_vacas = load_workbook(BytesIO(response_vacas.content), read_only=True)
        workbook_bois = load_workbook(BytesIO(response_bois.content), read_only=True)
        cabecalhos_vacas = [cell.value for cell in workbook_vacas.active[1]]
        cabecalhos_bois = [cell.value for cell in workbook_bois.active[1]]

        self.assertEqual(cabecalhos_vacas, [campo["titulo"] for campo in CAMPOS_VACA.values()])
        self.assertEqual(cabecalhos_bois, [campo["titulo"] for campo in CAMPOS_BOI.values()])
        self.assertEqual(cabecalhos_vacas[0], CAMPOS_VACA["numero_do_brinco"]["titulo"])
        self.assertEqual(cabecalhos_bois[0], CAMPOS_BOI["numero_do_brinco"]["titulo"])
        self.assertGreater(
            cabecalhos_vacas.index(CAMPOS_GENEALOGIA["brinco_pai"]["titulo"]),
            cabecalhos_vacas.index(CAMPOS_VACA["motivo_movimentacao"]["titulo"]),
        )
        self.assertGreater(
            cabecalhos_bois.index(CAMPOS_GENEALOGIA["brinco_pai"]["titulo"]),
            cabecalhos_bois.index(CAMPOS_BOI["situacao"]["titulo"]),
        )
        self.assertNotIn(CAMPOS_VACA["estabulo"]["titulo"], cabecalhos_bois)
        self.assertNotIn(CAMPOS_VACA["motivo_movimentacao"]["titulo"], cabecalhos_bois)

    def test_numeric_parsers_reject_fractional_tags_and_non_finite_values(self):
        with self.assertRaises(ValueError):
            parse_inteiro(910001.5)
        with self.assertRaises(ValueError):
            parse_decimal(float("nan"))
        with self.assertRaises(ValueError):
            parse_decimal(float("inf"))
        self.assertEqual(parse_decimal("1.234,56"), Decimal("1234.56"))

    def test_vaca_import_preview_does_not_save_and_confirmation_saves(self):
        upload = self.arquivo(
            "vacas.xlsx",
            ["Número do Brinco", "Nome do Bovino", "Raça"],
            [910002, "Vaca importada", "Holandesa"],
        )
        preview = self.client.post(
            "/importacao/vacas/?dry_run=true",
            {"file": upload},
            format="multipart",
        )
        self.assertEqual(preview.status_code, 200)
        self.assertTrue(preview.data["dry_run"])
        self.assertEqual(preview.data["total_importados"], 1)
        self.assertFalse(Cow.objects.filter(register_number=910002).exists())

        upload = self.arquivo(
            "vacas.xlsx",
            ["Número do Brinco", "Nome do Bovino", "Raça"],
            [910002, "Vaca importada", "Holandesa"],
        )
        saved = self.client.post(
            "/importacao/vacas/?abortar_se_houver_erros=true",
            {"file": upload},
            format="multipart",
        )
        self.assertEqual(saved.status_code, 201)
        self.assertEqual(saved.data["total_importados"], 1)
        self.assertTrue(Cow.objects.filter(register_number=910002).exists())

    def test_vaca_import_saves_optional_genealogy_by_brincos(self):
        response = self.client.post(
            "/importacao/vacas/",
            {
                "file": self.arquivo(
                    "vacas_genealogia.xlsx",
                    [
                        "Número do Brinco",
                        "Nome do Bovino",
                        "Raça",
                        "Brinco do Pai",
                        "Brinco da Mãe",
                        "Brinco do Bisavô (pai do avô paterno)",
                    ],
                    [910003, "Vaca com genealogia", "Holandesa", 820001, 820002, 720001],
                )
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 201)
        vaca = Cow.objects.get(register_number=910003)
        self.assertEqual(vaca.brinco_pai, 820001)
        self.assertEqual(vaca.brinco_mae, 820002)
        self.assertEqual(vaca.brinco_bisavo_pai_avo_paterno, 720001)

    def test_vaca_import_saves_all_genealogy_fields_from_template_headers(self):
        cabecalhos_genealogia = [
            meta["titulo"] for meta in CAMPOS_GENEALOGIA.values()
        ]
        brincos_genealogia = list(range(830001, 830001 + len(cabecalhos_genealogia)))
        cabecalhos = [
            CAMPOS_VACA["numero_do_brinco"]["titulo"],
            CAMPOS_VACA["nome"]["titulo"],
            CAMPOS_VACA["raca"]["titulo"],
            *cabecalhos_genealogia,
        ]
        valores = [910004, "Vaca com árvore completa", "Holandesa", *brincos_genealogia]
        preview = self.client.post(
            "/importacao/vacas/?dry_run=true",
            {"file": self.arquivo("vacas_arvore_completa.xlsx", cabecalhos, valores)},
            format="multipart",
        )
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(preview.data["total_ancestrais_cadastrados"], len(brincos_genealogia))
        self.assertFalse(GenealogicalAnimal.objects.exists())

        response = self.client.post(
            "/importacao/vacas/",
            {
                "file": self.arquivo(
                    "vacas_arvore_completa.xlsx",
                    cabecalhos,
                    valores,
                )
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["total_ancestrais_cadastrados"], len(brincos_genealogia))
        vaca = Cow.objects.get(register_number=910004)
        for campo, brinco in zip(CAMPOS_GENEALOGIA, brincos_genealogia):
            self.assertEqual(getattr(vaca, campo), brinco)
            self.assertEqual(
                GenealogicalAnimal.objects.get(register_number=brinco).sex,
                SEXO_POR_CAMPO_GENEALOGIA[campo],
            )

    def test_vaca_import_reuses_known_ancestors_and_rejects_sex_mismatch(self):
        pai = Bull.objects.create(
            name="Pai cadastrado",
            breed=self.breed,
            register_number=820001,
        )
        mae = Cow.objects.create(
            name="Mãe cadastrada",
            breed=self.breed,
            register_number=820002,
        )
        headers = ["Número do Brinco", "Nome do Bovino", "Raça", "Brinco do Pai", "Brinco da Mãe"]
        response = self.client.post(
            "/importacao/vacas/",
            {
                "file": self.arquivo(
                    "vacas_pais_existentes.xlsx",
                    headers,
                    [910005, "Filha", "Holandesa", pai.register_number, mae.register_number],
                )
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, 201)
        self.assertFalse(GenealogicalAnimal.objects.exists())

        GenealogicalAnimal.objects.create(register_number=820003, sex="F")
        parcial = self.client.post(
            "/importacao/vacas/",
            {
                "file": self.arquivo(
                    "vacas_sexo_incompativel.xlsx",
                    headers,
                    [910006, "Filha inválida", "Holandesa", 820003, None],
                    [910007, "Filha válida", "Holandesa", None, None],
                )
            },
            format="multipart",
        )
        self.assertEqual(parcial.status_code, 201)
        self.assertEqual(parcial.data["total_importados"], 1)
        self.assertEqual(parcial.data["total_falhas"], 1)
        self.assertEqual(len(parcial.data["erros"]), 1)
        self.assertFalse(Cow.objects.filter(register_number=910006).exists())
        self.assertTrue(Cow.objects.filter(register_number=910007).exists())
        self.assertEqual(GenealogicalAnimal.objects.count(), 1)

    def test_vaca_reimport_updates_same_record_preserves_blank_fields_and_appends_weight(self):
        vaca = Cow.objects.create(
            name="Mimosa",
            breed=self.breed,
            register_number=910007,
            status="inactive",
            score=Decimal("3.25"),
            reproductive_status=False,
            brinco_pai=820007,
            brinco_mae=820008,
        )
        WeightHistory.objects.create(
            animal=vaca,
            weight=Decimal("450.00"),
            weighing_date=date(2026, 1, 1),
        )
        headers = [
            CAMPOS_VACA["numero_do_brinco"]["titulo"],
            CAMPOS_VACA["nome"]["titulo"],
            CAMPOS_VACA["raca"]["titulo"],
            CAMPOS_VACA["peso"]["titulo"],
            CAMPOS_GENEALOGIA["brinco_avo_materna"]["titulo"],
        ]
        response = self.client.post(
            "/importacao/vacas/",
            {
                "file": self.arquivo(
                    "vaca_reimportada.xlsx",
                    headers,
                    [910007, "Mimosa", "Holandesa", 459, 810010],
                )
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total_cadastrados"], 0)
        self.assertEqual(response.data["total_atualizados"], 1)
        vaca.refresh_from_db()
        self.assertEqual(vaca.pk, Cow.objects.get(register_number=910007).pk)
        self.assertEqual(vaca.register_number, 910007)
        self.assertEqual(vaca.brinco_pai, 820007)
        self.assertEqual(vaca.brinco_mae, 820008)
        self.assertEqual(vaca.brinco_avo_materna, 810010)
        self.assertEqual(vaca.status, "inactive")
        self.assertEqual(vaca.score, Decimal("3.25"))
        self.assertFalse(vaca.reproductive_status)
        self.assertEqual(WeightHistory.objects.filter(animal=vaca).count(), 2)
        self.assertEqual(
            WeightHistory.objects.filter(animal=vaca)
            .order_by("-weighing_date", "-id")
            .first()
            .weight,
            Decimal("459.00"),
        )

    def test_vaca_reimport_rejects_changes_to_existing_parents(self):
        vaca = Cow.objects.create(
            name="Mimosa",
            breed=self.breed,
            register_number=910008,
            brinco_pai=820009,
            brinco_mae=820010,
        )
        response = self.client.post(
            "/importacao/vacas/?abortar_se_houver_erros=true",
            {
                "file": self.arquivo(
                    "vaca_pais_inalteraveis.xlsx",
                    ["Número do Brinco", "Nome do Bovino", "Raça", "Brinco da Mãe"],
                    [910008, "Mimosa", "Holandesa", 820011],
                )
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("não pode ser alterado", response.data["erros"][0]["erros"][0])
        vaca.refresh_from_db()
        self.assertEqual(vaca.brinco_mae, 820010)
        self.assertFalse(WeightHistory.objects.filter(animal=vaca).exists())

    def test_bull_import_supports_optional_genealogy_and_preview(self):
        cabecalhos = [
            "Número do Brinco",
            "Brinco do Pai",
            "Brinco da Mãe",
            "Brinco do Bisavô (pai do avô paterno)",
            "Nome do Boi",
            "Raça",
            "Situação",
        ]
        linhas = [
            [920001, 820001, 820002, 720001, "Touro com genealogia", "Holandesa", "Ativo"],
            [920002, None, None, None, "Touro sem genealogia", "Holandesa", "Ativo"],
        ]
        preview = self.client.post(
            "/importacao/bois/?dry_run=true",
            {"file": self.arquivo("bois.xlsx", cabecalhos, *linhas)},
            format="multipart",
        )

        self.assertEqual(preview.status_code, 200)
        self.assertEqual(preview.data["total_importados"], 2)
        self.assertFalse(Bull.objects.exists())
        self.assertFalse(GenealogicalAnimal.objects.exists())

        saved = self.client.post(
            "/importacao/bois/",
            {"file": self.arquivo("bois.xlsx", cabecalhos, *linhas)},
            format="multipart",
        )

        self.assertEqual(saved.status_code, 201)
        self.assertEqual(saved.data["total_importados"], 2)
        self.assertEqual(saved.data["total_ancestrais_cadastrados"], 3)
        touro = Bull.objects.get(register_number=920001)
        self.assertEqual(touro.brinco_pai, 820001)
        self.assertEqual(touro.brinco_mae, 820002)
        self.assertEqual(touro.brinco_bisavo_pai_avo_paterno, 720001)
        self.assertEqual(GenealogicalAnimal.objects.get(register_number=820001).sex, "M")
        self.assertEqual(GenealogicalAnimal.objects.get(register_number=820002).sex, "F")
        self.assertEqual(GenealogicalAnimal.objects.get(register_number=720001).sex, "M")
        touro_sem_genealogia = Bull.objects.get(register_number=920002)
        self.assertIsNone(touro_sem_genealogia.brinco_pai)
        self.assertIsNone(touro_sem_genealogia.brinco_bisavo_pai_avo_paterno)

    def test_import_rejects_fractional_animal_and_genealogy_brincos(self):
        response = self.client.post(
            "/importacao/bois/",
            {
                "file": self.arquivo(
                    "bois_invalidos.xlsx",
                    ["Número do Brinco", "Brinco do Pai", "Nome do Boi", "Raça"],
                    [920003.5, None, "Brinco fracionário", "Holandesa"],
                    [920004, 820004.5, "Genealogia fracionária", "Holandesa"],
                )
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total_importados"], 0)
        self.assertEqual(response.data["total_falhas"], 2)
        self.assertFalse(Bull.objects.filter(register_number__in=[920003, 920004]).exists())

    def test_cow_import_saves_birth_weight_and_initial_movement_in_batches(self):
        quadrant = Quadrant.objects.create(
            name="Lote de entrada",
            description="Teste de importação",
            area=Decimal("10.00"),
            max_animals=20,
        )
        MovementType.objects.all().delete()
        movement_type = MovementType.objects.create(name="Entrada")
        occurrence = BirthOccurrence.objects.create(description="Parto normal")
        birth_date = date(2022, 5, 10)
        entry_date = date(2026, 11, 20)

        with CaptureQueriesContext(connection) as queries:
            response = self.client.post(
                "/importacao/vacas/",
                {
                    "file": self.arquivo(
                        "vacas_com_movimentacao.xlsx",
                        [
                            "Número do Brinco",
                            "Nome do Bovino",
                            "Raça",
                            "Data de Nascimento",
                            "Peso do Bovino (kg)",
                            "Estábulo Inicial",
                            "Data de Entrada",
                            "Motivo da Lotação",
                        ],
                        [
                            910004,
                            "Vaca completa",
                            "Holandesa",
                            birth_date,
                            48.5,
                            quadrant.name,
                            entry_date,
                            "Entrada inicial",
                        ],
                    )
                },
                format="multipart",
            )

        self.assertEqual(response.status_code, 201)
        inserts = [
            query["sql"].upper()
            for query in queries
            if query["sql"].lstrip().upper().startswith("INSERT INTO")
        ]
        for model in (Cow, Birth, WeightHistory, AnimalMovement):
            table = model._meta.db_table.upper()
            self.assertEqual(sum(f'INTO "{table}"' in query for query in inserts), 1)
        cow = Cow.objects.get(register_number=910004)
        self.assertEqual(cow.birth.date, birth_date)
        self.assertEqual(cow.birth.occurrence, occurrence)
        self.assertEqual(cow.birth.weight, Decimal("48.50"))
        self.assertTrue(
            WeightHistory.objects.filter(
                animal=cow,
                weight=Decimal("48.50"),
                weighing_date=entry_date,
            ).exists()
        )
        self.assertTrue(
            AnimalMovement.objects.filter(
                animal=cow,
                quadrant=quadrant,
                movement_type=movement_type,
                movement_reason="Entrada inicial",
            ).exists()
        )

    def test_cow_import_reports_missing_birth_or_movement_configuration(self):
        quadrant = Quadrant.objects.create(
            name="Lote sem configuração",
            description="Teste de pré-requisitos",
            area=Decimal("10.00"),
            max_animals=20,
        )
        MovementType.objects.all().delete()
        BirthOccurrence.objects.all().delete()

        response = self.client.post(
            "/importacao/vacas/",
            {
                "file": self.arquivo(
                    "vacas_sem_configuracao.xlsx",
                    [
                        "Número do Brinco",
                        "Nome do Bovino",
                        "Raça",
                        "Data de Nascimento",
                        "Estábulo Inicial",
                    ],
                    [910005, "Vaca sem configuração", "Holandesa", date(2022, 1, 1), quadrant.name],
                )
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total_importados"], 0)
        self.assertEqual(response.data["total_falhas"], 1)
        self.assertFalse(Cow.objects.filter(register_number=910005).exists())
        erros = " ".join(response.data["erros"][0]["erros"])
        self.assertIn("ocorrência de nascimento", erros)
        self.assertIn("tipo de movimentação", erros)

        BirthOccurrence.objects.create(description="Natimorto")
        response_with_wrong_occurrence = self.client.post(
            "/importacao/vacas/",
            {
                "file": self.arquivo(
                    "vacas_ocorrencia_inadequada.xlsx",
                    [
                        "Número do Brinco",
                        "Nome do Bovino",
                        "Raça",
                        "Data de Nascimento",
                        "Estábulo Inicial",
                    ],
                    [910007, "Vaca sem ocorrência normal", "Holandesa", date(2022, 1, 1), quadrant.name],
                )
            },
            format="multipart",
        )

        self.assertEqual(response_with_wrong_occurrence.data["total_importados"], 0)
        self.assertFalse(Cow.objects.filter(register_number=910007).exists())
        erros = " ".join(response_with_wrong_occurrence.data["erros"][0]["erros"])
        self.assertIn("ocorrência de nascimento normal", erros)

    def test_cow_import_does_not_silently_default_invalid_status_values(self):
        response = self.client.post(
            "/importacao/vacas/",
            {
                "file": self.arquivo(
                    "vacas_status_invalido.xlsx",
                    [
                        "Número do Brinco",
                        "Nome do Bovino",
                        "Raça",
                        "Situação",
                        "Apta Reprodução",
                    ],
                    [910006, "Vaca com status inválido", "Holandesa", "Atvo", "Talvez"],
                )
            },
            format="multipart",
        )

        self.assertEqual(response.data["total_importados"], 0)
        self.assertEqual(response.data["total_falhas"], 1)
        self.assertFalse(Cow.objects.filter(register_number=910006).exists())
        erros = " ".join(response.data["erros"][0]["erros"])
        self.assertIn("Situação", erros)
        self.assertIn("Apta Reprodução", erros)

    def test_import_rejects_header_only_workbook(self):
        response = self.client.post(
            "/importacao/bois/",
            {
                "file": self.arquivo(
                    "bois_vazio.xlsx",
                    ["Número do Brinco", "Nome do Boi", "Raça"],
                )
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("não possui linhas de dados", response.data["erro"])

    def test_milking_collective_rateio_preserves_total_and_uses_latest_movements(self):
        lote = Quadrant.objects.create(
            name="Lote ordenha",
            description="Teste de rateio",
            area=Decimal("10.00"),
            max_animals=20,
        )
        outro_lote = Quadrant.objects.create(
            name="Outro lote",
            description="Destino mais recente",
            area=Decimal("10.00"),
            max_animals=20,
        )
        movement_type = MovementType.objects.create(name="Troca de lote")
        data_anterior = date(2026, 11, 1)
        data_mais_recente = date(2026, 11, 2)
        AnimalMovement.objects.create(
            animal=self.cow,
            quadrant=lote,
            movement_type=movement_type,
            movement_date=data_anterior,
            movement_reason="Entrada",
        )
        AnimalMovement.objects.create(
            animal=self.cow,
            quadrant=outro_lote,
            movement_type=movement_type,
            movement_date=data_mais_recente,
            movement_reason="Transferência",
        )
        vacas_no_lote = [
            Cow.objects.create(
                name=f"Vaca lote {indice}",
                breed=self.breed,
                register_number=910010 + indice,
            )
            for indice in range(3)
        ]
        for cow in vacas_no_lote:
            AnimalMovement.objects.create(
                animal=cow,
                quadrant=lote,
                movement_type=movement_type,
                movement_date=data_anterior,
                movement_reason="Entrada",
            )

        with CaptureQueriesContext(connection) as queries:
            response = self.client.post(
                "/importacao/ordenhas/",
                {
                    "file": self.arquivo(
                        "ordenhas_coletivas.xlsx",
                        ["Estábulo da Ordenha", "Produção (Litros)", "Data da Ordenha"],
                        [lote.name, 10, date(2026, 11, 20)],
                    )
                },
                format="multipart",
            )

        self.assertEqual(response.status_code, 201)
        milkings = list(Milking.objects.order_by("animal_id"))
        self.assertEqual(len(milkings), 3)
        self.assertEqual(
            sum((milking.milk_production for milking in milkings), Decimal("0.00")),
            Decimal("10.00"),
        )
        self.assertFalse(Milking.objects.filter(animal=self.cow).exists())
        movement_selects = [
            query["sql"] for query in queries
            if "SELECT" in query["sql"].upper() and "animal_movements_animalmovement" in query["sql"]
        ]
        self.assertEqual(len(movement_selects), 1)

        small_rateio = self.client.post(
            "/importacao/ordenhas/",
            {
                "file": self.arquivo(
                    "ordenhas_rateio_insuficiente.xlsx",
                    ["Estábulo da Ordenha", "Produção (Litros)", "Data da Ordenha"],
                    [lote.name, 0.02, date(2026, 11, 20)],
                )
            },
            format="multipart",
        )
        self.assertEqual(small_rateio.data["total_importados"], 0)
        self.assertEqual(small_rateio.data["total_falhas"], 1)
        self.assertEqual(Milking.objects.count(), 3)

    def test_milking_import_preview_does_not_save_and_confirmation_saves(self):
        values = ["Número do Brinco", "Produção (Litros)", "Data da Ordenha"]
        row = [self.cow.register_number, 12.5, date(2026, 11, 20)]
        preview = self.client.post(
            "/importacao/ordenhas/?dry_run=true",
            {"file": self.arquivo("ordenhas.xlsx", values, row)},
            format="multipart",
        )
        self.assertEqual(preview.status_code, 200)
        self.assertTrue(preview.data["dry_run"])
        self.assertEqual(preview.data["total_importados"], 1)
        self.assertFalse(Milking.objects.exists())

        saved = self.client.post(
            "/importacao/ordenhas/",
            {"file": self.arquivo("ordenhas.xlsx", values, row)},
            format="multipart",
        )
        self.assertEqual(saved.status_code, 201)
        self.assertEqual(saved.data["total_importados"], 1)
        self.assertTrue(Milking.objects.filter(animal=self.cow).exists())

    def test_milking_confirmation_aborts_when_any_row_is_invalid(self):
        response = self.client.post(
            "/importacao/ordenhas/?abortar_se_houver_erros=true",
            {
                "file": self.arquivo(
                    "ordenhas.xlsx",
                    ["Número do Brinco", "Produção (Litros)", "Data da Ordenha"],
                    [self.cow.register_number, 12.5, date(2026, 11, 20)],
                    [919999, 10.0, date(2026, 11, 20)],
                )
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Milking.objects.exists())
