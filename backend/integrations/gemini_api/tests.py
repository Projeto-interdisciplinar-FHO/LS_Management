from unittest.mock import MagicMock

from django.test import TestCase

from apps.herd.breeds.models import Breed
from apps.herd.cattle.models import Bull, Cow
from .genealogy_extractor import GenealogyExtractor
from .genealogy_service import GenealogyReproductionService
from .reproduction_adapter import GeminiReproductionAdapter


class GenealogyValidationTests(TestCase):
    def test_missing_animal_ids_return_an_explicit_analysis_status(self):
        extractor = MagicMock()
        adapter = MagicMock()

        result = GenealogyReproductionService(
            extractor=extractor,
            adapter=adapter,
        ).validar_cruzamento()

        self.assertEqual(result["status"], "ERRO_PARAMETROS")
        self.assertIn("A IA não gerou", result["analise_zootecnica_complementar"])
        extractor.extrair_arvore_completa.assert_not_called()
        adapter.validar_reproducao.assert_not_called()

    def test_shared_ancestor_generates_report_and_still_blocks_approval(self):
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
        client.models.generate_content.return_value.text = (
            '{"apto": true, "status": "APROVADO", '
            '"analise_genealogica": "Há um ancestral compartilhado nas linhagens.", '
            '"analise_zootecnica_complementar": "ECC adequado e status reprodutivo ativo.", '
            '"veredito_final": "Avaliar riscos antes do acasalamento."}'
        )

        result = GeminiReproductionAdapter(client=client).validar_reproducao(
            data["femea"],
            data["macho"],
            data["parentesco_direto_detectado"],
        )

        self.assertFalse(result["apto"])
        self.assertEqual(result["status"], "REPROVADO_CONSANGUINIDADE")
        self.assertTrue(result["hard_block"])
        self.assertEqual(result["ancestrais_comuns"][0]["id"], 820123)
        self.assertEqual(
            result["analise_zootecnica_complementar"],
            "ECC adequado e status reprodutivo ativo.",
        )
        self.assertIn("ancestral compartilhado", result["analise_genealogica"])
        self.assertIn("reprovado por consanguinidade", result["veredito_final"])
        self.assertIn("Avaliar riscos", result["veredito_final"])
        prompt = client.models.generate_content.call_args.kwargs["contents"]
        self.assertIn("Este cruzamento DEVE ser reprovado por consanguinidade", prompt)
        self.assertIn("ECC", prompt)
        client.models.generate_content.assert_called_once()

    def test_empty_genealogy_is_still_sent_to_ai_for_analysis(self):
        client = MagicMock()
        client.models.generate_content.return_value.text = (
            '{"apto": true, "status": "APROVADO", '
            '"analise_zootecnica_complementar": "Parecer técnico gerado pela IA."}'
        )

        result = GeminiReproductionAdapter(client=client).validar_reproducao(
            {"genealogia_completa": False},
            {"genealogia_completa": False},
        )

        self.assertTrue(result["apto"])
        self.assertEqual(result["status"], "APROVADO")
        self.assertEqual(
            result["analise_zootecnica_complementar"],
            "Parecer técnico gerado pela IA.",
        )
        client.models.generate_content.assert_called_once()

    def test_approval_is_rejected_if_ai_omits_technical_analysis(self):
        client = MagicMock()
        client.models.generate_content.return_value.text = (
            '{"apto": true, "status": "APROVADO"}'
        )

        result = GeminiReproductionAdapter(client=client).validar_reproducao(
            {"genealogia_completa": False},
            {"genealogia_completa": False},
        )

        self.assertFalse(result["apto"])
        self.assertEqual(result["status"], "ERRO_PROCESSAMENTO_IA")
        self.assertIn("não forneceu a análise zootécnica", result["analise_zootecnica_complementar"])

    def test_fallback_model_returns_analysis_when_primary_model_fails(self):
        client = MagicMock()
        client.models.generate_content.side_effect = [
            RuntimeError("Modelo principal indisponível"),
            MagicMock(
                text=(
                    '{"apto": false, "status": "ALERTA_ZOOTECNICO", '
                    '"analise_zootecnica_complementar": "Parecer técnico pelo modelo alternativo."}'
                )
            ),
        ]

        result = GeminiReproductionAdapter(client=client).validar_reproducao(
            {"escore_ecc": 3.0},
            {"raca": "Teste"},
        )

        self.assertEqual(
            result["analise_zootecnica_complementar"],
            "Parecer técnico pelo modelo alternativo.",
        )
        self.assertEqual(client.models.generate_content.call_count, 2)
        self.assertEqual(
            client.models.generate_content.call_args_list[0].kwargs["model"],
            "gemini-3.6-flash",
        )
        self.assertEqual(
            client.models.generate_content.call_args_list[1].kwargs["model"],
            "gemini-3.5-flash-lite",
        )
