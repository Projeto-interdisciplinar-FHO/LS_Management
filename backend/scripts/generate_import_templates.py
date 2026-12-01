"""Generate the frontend and backend Excel import templates."""

import os
import sys
from pathlib import Path


project_root = Path(__file__).resolve().parents[2]
backend_root = project_root / 'backend'
sys.path.insert(0, str(backend_root))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

import django

django.setup()

from apps.importacao.bois import CAMPOS_BOI
from apps.importacao.excel_utils import CAMPOS_GENEALOGIA, criar_workbook_importacao
from apps.importacao.vacas import CAMPOS_VACA


genealogia_exemplo = {
    chave: meta['exemplo']
    for chave, meta in CAMPOS_GENEALOGIA.items()
}

modelos = {
    'modelo_importacao_vacas.xlsx': (
        'Cadastro de Vacas',
        CAMPOS_VACA,
        [
            {
                'numero_do_brinco': 3001,
                'nome': 'Mimosa',
                'raca': 'Holandesa',
                'data_nascimento': '15/03/2023',
                'peso': 480.5,
                'situacao': 'Ativo',
                'escore': 3.5,
                'status_reprodutivo': 'Sim',
                'estabulo': 'Estábulo A - Lactação',
                'data_entrada': '20/11/2026',
                'motivo_movimentacao': 'Lotação inicial',
                **genealogia_exemplo,
            },
            {
                'numero_do_brinco': 3002,
                'nome': 'Estrela',
                'raca': 'Girolando',
                'data_nascimento': '10/04/2022',
                'peso': 510,
                'situacao': 'Ativo',
                'escore': 3.75,
                'status_reprodutivo': 'Sim',
                'estabulo': 'Estábulo A - Lactação',
                'data_entrada': '20/11/2026',
                'motivo_movimentacao': 'Lotação inicial',
            },
        ],
    ),
    'modelo_importacao_bois.xlsx': (
        'Cadastro de Bois',
        CAMPOS_BOI,
        [
            {
                'numero_do_brinco': 4001,
                'nome': 'Touro 01',
                'raca': 'Holandesa',
                'situacao': 'Ativo',
                **genealogia_exemplo,
            },
            {
                'numero_do_brinco': 4002,
                'nome': 'Touro 02',
                'raca': 'Girolando',
                'situacao': 'Ativo',
            },
        ],
    ),
}

for diretorio in (
    project_root / 'frontend' / 'public' / 'modelos',
    backend_root / 'apps' / 'importacao' / 'modelos',
):
    diretorio.mkdir(parents=True, exist_ok=True)
    for nome_arquivo, (titulo, campos, linhas) in modelos.items():
        buffer = criar_workbook_importacao(titulo, campos, linhas)
        caminho = diretorio / nome_arquivo
        caminho.write_bytes(buffer.getvalue())
        print(f'Created import template at {caminho}')
