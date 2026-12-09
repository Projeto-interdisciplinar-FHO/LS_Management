from unittest.mock import MagicMock

from django.test import TestCase

from apps.herd.breeds.models import Breed
from apps.herd.cattle.models import Bull, Cow
from .genealogy_extractor import GenealogyExtractor
from .reproduction_adapter import GeminiReproductionAdapter


class GenealogyValidationTests(TestCase):
    def test_shared_ancestor_blocks_approval_before_calling_ai(self):
        breed = Breed.objects.create(name="Teste")
        femea = Cow.objects.create(
            name="Matriz teste",
            breed=breed,
            register_number=900001,
            brinco_avo_materno=820123,
        )
        macho = Bull.objects.create(
            name="Touro teste",
            breed=breed,
            register_number=900003,
            brinco_bisavo_pai_avo_paterno=820123,
        )
        data = GenealogyExtractor().extrair_arvore_completa(femea.id, macho.id)
        client = MagicMock()

        result = GeminiReproductionAdapter(client=client).validar_reproducao(
            data["femea"],
            data["macho"],
            data["parentesco_direto_detectado"],
        )

        self.assertFalse(result["apto"])
        self.assertEqual(result["status"], "REPROVADO_CONSANGUINIDADE")
        self.assertTrue(result["hard_block"])
        self.assertEqual(result["ancestrais_comuns"][0]["id"], 820123)
        client.models.generate_content.assert_not_called()

    def test_empty_genealogy_is_still_sent_to_ai_for_analysis(self):
        client = MagicMock()
        client.models.generate_content.return_value.text = (
            '{"apto": true, "status": "APROVADO"}'
        )

        result = GeminiReproductionAdapter(client=client).validar_reproducao(
            {"genealogia_completa": False},
            {"genealogia_completa": False},
        )

        self.assertTrue(result["apto"])
        self.assertEqual(result["status"], "APROVADO")
        client.models.generate_content.assert_called_once()
