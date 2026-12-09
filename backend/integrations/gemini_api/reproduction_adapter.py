"""
Adapter para integração com a API do Google Gemini voltado à validação genealógica e reprodutiva.
Segue o padrão de projeto Adapter adotado na arquitetura do LS. Management.
Possui camada de fail-safe determinística para garantir 100% de segurança genética.
"""

import os
import json
import re
from typing import Dict, Any, Optional
from google import genai
from dotenv import load_dotenv

from .reproduction_builder import ReproductionPromptBuilder

load_dotenv()
_env_path = os.path.join(os.path.dirname(__file__), "..", "..", ".env")
if os.path.exists(_env_path):
    load_dotenv(_env_path)


class GeminiReproductionAdapter:
    """Adapta o cliente Gemini ao contrato de validação genealógica e reprodutiva."""

    MODEL = "gemini-3.6-flash"
    FALLBACK_MODELS = ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite")

    def __init__(self, client=None):
        api_key = (os.getenv("API_KEY") or "").strip()
        self.client = client or (genai.Client(api_key=api_key) if api_key else None)

    def validar_reproducao(
        self,
        dados_femea: Dict[str, Any],
        dados_macho: Dict[str, Any],
        parentesco_direto: Optional[Dict[str, Any]] = None,
        observacoes: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Envia a árvore genealógica de ambos os animais para análise do Gemini
        e retorna o diagnóstico estruturado sobre consanguinidade e viabilidade reprodutiva.
        """
        # Sem a chave da API, não há como gerar o parecer técnico pelo Gemini.
        if not self.client:
            resultado = {
                "apto": False,
                "status": "ERRO_CONFIGURACAO",
                "nivel_risco_consanguinidade": "DESCONHECIDO",
                "geracao_parentesco_detectada": None,
                "ancestrais_comuns": [],
                "analise_genealogica": "Análise indisponível: Chave de API (API_KEY) do Gemini não configurada no ambiente.",
                "analise_zootecnica_complementar": "Parecer zootécnico indisponível: configure a API_KEY do Gemini.",
                "veredito_final": "Configurar a API_KEY no arquivo .env para executar a validação por IA."
            }
            return self._aplicar_bloqueio_parentesco(resultado, dados_macho, parentesco_direto)

        prompt = (
            ReproductionPromptBuilder()
            .com_femea(dados_femea)
            .com_macho(dados_macho)
            .com_parentesco_direto(parentesco_direto)
            .com_observacoes(observacoes or "Avaliação pré-inseminação")
            .build()
        )

        try:
            response = None
            last_error = None
            modelos = (self.MODEL, *[m for m in self.FALLBACK_MODELS if m != self.MODEL])
            for modelo in modelos:
                try:
                    response = self.client.models.generate_content(
                        model=modelo,
                        contents=prompt,
                    )
                    break
                except Exception as exc:
                    last_error = exc
            if response is None:
                raise last_error or RuntimeError("Nenhum modelo Gemini respondeu.")

            raw_text = response.text or ""
            resultado = self._parse_json_response(raw_text)
            if not isinstance(resultado, dict):
                raise ValueError("A resposta do Gemini não contém um objeto JSON.")

            analise_tecnica = resultado.get("analise_zootecnica_complementar")
            if not isinstance(analise_tecnica, str) or not analise_tecnica.strip():
                resultado.update({
                    "apto": False,
                    "status": "ERRO_PROCESSAMENTO_IA",
                    "analise_zootecnica_complementar": (
                        "O Gemini não forneceu a análise zootécnica complementar; "
                        "a aprovação não pode ser considerada concluída."
                    ),
                    "veredito_final": "Análise incompleta: o parecer zootécnico não foi retornado.",
                })

            if parentesco_direto:
                return self._aplicar_bloqueio_parentesco(
                    resultado,
                    dados_macho,
                    parentesco_direto,
                )

            return resultado

        except Exception as error:
            resultado = {
                "apto": False,
                "status": "ERRO_PROCESSAMENTO_IA",
                "nivel_risco_consanguinidade": "DESCONHECIDO",
                "geracao_parentesco_detectada": None,
                "ancestrais_comuns": [],
                "analise_genealogica": f"Falha na comunicação com o Gemini: {str(error)}",
                "analise_zootecnica_complementar": (
                    "Não foi possível gerar o parecer zootécnico porque a comunicação com o Gemini falhou."
                ),
                "veredito_final": "Não foi possível concluir a análise de consanguinidade por IA."
            }
            return self._aplicar_bloqueio_parentesco(resultado, dados_macho, parentesco_direto)

    def _aplicar_bloqueio_parentesco(
        self,
        resultado: Dict[str, Any],
        dados_macho: Dict[str, Any],
        parentesco_direto: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        if not parentesco_direto:
            return resultado

        descricao = parentesco_direto.get("descricao") or "Foi identificado parentesco entre os animais."
        analise_genealogica = resultado.get("analise_genealogica")
        if not isinstance(analise_genealogica, str) or not analise_genealogica.strip():
            analise_genealogica = descricao
        elif descricao not in analise_genealogica:
            analise_genealogica = f"{analise_genealogica.strip()} {descricao}"

        veredito_ia = resultado.get("veredito_final")
        veredito_final = f"Cruzamento reprovado por consanguinidade: {descricao}"
        if isinstance(veredito_ia, str) and veredito_ia.strip():
            veredito_final = f"{veredito_final} Parecer da IA: {veredito_ia.strip()}"

        resultado.update({
            "apto": False,
            "status": "REPROVADO_CONSANGUINIDADE",
            "hard_block": True,
            "bloqueio_motivo": descricao,
            "nivel_risco_consanguinidade": (
                "CRITICO" if parentesco_direto.get("grau") == 1 else "ALTO"
            ),
            "geracao_parentesco_detectada": parentesco_direto.get("grau"),
            "ancestrais_comuns": parentesco_direto.get("ancestrais_comuns") or [
                {
                    "id": dados_macho.get("id"),
                    "nome": dados_macho.get("nome"),
                    "parentesco_na_femea": parentesco_direto.get("tipo"),
                    "parentesco_no_macho": "O próprio reprodutor",
                }
            ],
            "analise_genealogica": analise_genealogica,
            "veredito_final": veredito_final,
        })
        return resultado

    def _parse_json_response(self, text: str) -> Dict[str, Any]:
        """Limpa e converte a resposta do Gemini para dicionário Python."""
        clean_text = text.strip()

        # Remove delimitadores de código markdown caso o modelo tenha incluído
        if clean_text.startswith("```json"):
            clean_text = clean_text[7:]
        elif clean_text.startswith("```"):
            clean_text = clean_text[3:]
        if clean_text.endswith("```"):
            clean_text = clean_text[:-3]

        clean_text = clean_text.strip()

        try:
            return json.loads(clean_text)
        except json.JSONDecodeError:
            match = re.search(r"(\{.*\})", clean_text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(1))
                except Exception:
                    pass

            return {
                "apto": False,
                "status": "RESPOSTA_NAO_ESTRUTURADA",
                "nivel_risco_consanguinidade": "ALERTA",
                "geracao_parentesco_detectada": None,
                "ancestrais_comuns": [],
                "analise_genealogica": clean_text,
                "analise_zootecnica_complementar": "",
                "veredito_final": "A IA retornou um parecer em formato de texto livre."
            }
