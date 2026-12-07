"""Importação e geração de modelos XLSX para bois."""

from django.db import IntegrityError, transaction
from django.http import HttpResponse
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.herd.breeds.models import Breed
from apps.herd.cattle.models import Bull

from .excel_utils import (
    CAMPOS_GENEALOGIA,
    CELL_ALIGN_CENTER,
    CELL_ALIGN_LEFT,
    HEADER_FILL_PRIMARY,
    carregar_planilha_xlsx,
    criar_workbook_importacao,
    mapear_colunas,
    normalizar_cabecalho,
    parse_genealogia,
    parse_inteiro,
)
from .genealogia import (
    SEXO_POR_CAMPO_GENEALOGIA,
    cadastrar_ancestrais_genealogicos,
    carregar_sexos_genealogicos,
    coletar_brincos,
    validar_genealogia_linha,
)


CAMPOS_BOI = {
    'numero_do_brinco': {
        'titulo': 'Número do Brinco *',
        'aliases': [
            'numero_do_brinco', 'numero_brinco', 'brinco', 'registro',
            'numero_registro', 'register_number', 'tag', 'ear_tag'
        ],
        'obrigatorio': True,
        'largura': 20,
        'alinhamento': CELL_ALIGN_CENTER,
        'formato': 'inteiro',
        'exemplo': 3001,
        'descricao': 'Número de registro do brinco (único, número inteiro positivo).',
    },
    'nome': {
        'titulo': 'Nome do Boi *',
        'aliases': ['nome', 'nome_do_boi', 'nome_boi', 'identificacao', 'name'],
        'obrigatorio': True,
        'largura': 30,
        'alinhamento': CELL_ALIGN_LEFT,
        'formato': 'texto',
        'exemplo': 'Touro 01',
        'descricao': 'Nome ou identificação do boi (obrigatório).',
    },
    'raca': {
        'titulo': 'Raça *',
        'aliases': ['raca', 'breed', 'breed_name'],
        'obrigatorio': True,
        'largura': 22,
        'alinhamento': CELL_ALIGN_LEFT,
        'formato': 'texto',
        'exemplo': 'Holandesa',
        'descricao': 'Nome ou ID da raça cadastrada.',
    },
    'situacao': {
        'titulo': 'Situação',
        'aliases': ['situacao', 'status', 'estado', 'condicao'],
        'obrigatorio': False,
        'largura': 18,
        'alinhamento': CELL_ALIGN_CENTER,
        'formato': 'texto',
        'exemplo': 'Ativo',
        'descricao': 'Situação do boi: Ativo ou Inativo (padrão: Ativo).',
    },
    **CAMPOS_GENEALOGIA,
}

MAPA_SITUACAO = {
    'ativo': True,
    'active': True,
    'sim': True,
    's': True,
    'true': True,
    '1': True,
    'inativo': False,
    'inactive': False,
    'nao': False,
    'n': False,
    'false': False,
    '0': False,
    'vendido': False,
    'morto': False,
    'falecido': False,
    'deceased': False,
}


class ImportacaoBoisView(APIView):
    """Endpoint para importação e geração de modelo de bois."""

    permission_classes = [AllowAny]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        if request.query_params.get('formato') == 'json':
            return Response({
                'modulo': 'Importação de Bois',
                'formato_arquivo': 'xlsx',
                'descricao': (
                    'Importação de bois com genealogia opcional até a 3ª geração. '
                    'Parentes ausentes são cadastrados com brinco e sexo.'
                ),
                'campos': {
                    chave: {
                        'titulo_coluna': meta['titulo'],
                        'obrigatorio': meta['obrigatorio'],
                        'tipo': meta['formato'],
                        'exemplo': meta['exemplo'],
                        'descricao': meta['descricao'],
                        'aliases_aceitos': meta['aliases'],
                    }
                    for chave, meta in CAMPOS_BOI.items()
                }
            })

        if request.query_params.get('exportar') == 'true':
            return Response(
                {'erro': 'Exportação de bois ainda não está disponível.'},
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )

        return self._gerar_modelo_xlsx()

    def post(self, request):
        arquivo = request.FILES.get('file') or request.FILES.get('arquivo')
        if not arquivo:
            return Response(
                {'erro': 'Nenhum arquivo enviado. Envie o arquivo Excel no campo "file" ou "arquivo".'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        nome_arquivo = arquivo.name.lower()
        if not (nome_arquivo.endswith('.xlsx') or nome_arquivo.endswith('.csv')):
            return Response(
                {'erro': 'Formato inválido. O arquivo deve ser uma planilha Excel (.xlsx) ou CSV.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        dry_run = (
            request.query_params.get('dry_run', '').lower() in ('true', '1')
            or str(request.data.get('dry_run', '')).lower() in ('true', '1')
        )
        abortar_em_erro = (
            request.query_params.get('abortar_se_houver_erros', '').lower() in ('true', '1')
            or str(request.data.get('abortar_se_houver_erros', '')).lower() in ('true', '1')
        )

        try:
            cabecalhos, linhas_dados = carregar_planilha_xlsx(arquivo)
        except ValueError as erro:
            return Response({'erro': str(erro)}, status=status.HTTP_400_BAD_REQUEST)

        if not linhas_dados:
            return Response(
                {'erro': 'A planilha contém cabeçalhos, mas não possui linhas de dados para importar.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        indice_para_campo, campos_faltantes = mapear_colunas(cabecalhos, CAMPOS_BOI)
        if campos_faltantes:
            faltantes = [CAMPOS_BOI[campo]['titulo'] for campo in campos_faltantes]
            return Response(
                {
                    'erro': 'A planilha não contém todas as colunas obrigatórias.',
                    'colunas_faltantes': faltantes,
                    'colunas_encontradas': [cabecalho for cabecalho in cabecalhos if cabecalho],
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        brincos_da_planilha = coletar_brincos(
            linhas_dados,
            indice_para_campo,
            {"numero_do_brinco"},
        )
        brincos_genealogicos = coletar_brincos(
            linhas_dados,
            indice_para_campo,
            set(SEXO_POR_CAMPO_GENEALOGIA),
        )
        sexos_conhecidos = carregar_sexos_genealogicos(
            brincos_da_planilha | brincos_genealogicos
        )
        for brinco in brincos_da_planilha:
            sexos_conhecidos.setdefault(brinco, set()).add("M")
        sexos_ancestrais_importados = {}

        brincos_existentes = set(Bull.objects.values_list('register_number', flat=True))
        brincos_na_planilha = {}
        racas = list(Breed.objects.all())
        racas_por_nome = {normalizar_cabecalho(raca.name): raca for raca in racas}
        racas_por_id = {raca.id: raca for raca in racas}

        bois_para_criar = []
        relatorio_sucessos = []
        relatorio_erros = []

        for numero_linha, linha in linhas_dados:
            dados_linha = {
                chave: linha[indice] if indice < len(linha) else None
                for indice, chave in indice_para_campo.items()
            }
            erros_da_linha = []
            candidatos_genealogia_linha = {}
            genealogia, erros_genealogia = parse_genealogia(dados_linha)
            erros_da_linha.extend(erros_genealogia)
            erros_sexo_genealogia, candidatos_genealogia_linha = validar_genealogia_linha(
                genealogia,
                sexos_conhecidos,
                sexos_ancestrais_importados,
            )
            erros_da_linha.extend(erros_sexo_genealogia)

            brinco_bruto = dados_linha.get('numero_do_brinco')
            brinco_numero = None
            if brinco_bruto is None or str(brinco_bruto).strip() == '':
                erros_da_linha.append('Número do brinco é obrigatório.')
            else:
                try:
                    brinco_numero = parse_inteiro(brinco_bruto, positivo=True)
                    if brinco_numero in brincos_existentes:
                        erros_da_linha.append(f'O brinco {brinco_numero} já está cadastrado.')
                    elif brinco_numero in brincos_na_planilha:
                        erros_da_linha.append(
                            f'O brinco {brinco_numero} está repetido na linha {brincos_na_planilha[brinco_numero]}.'
                        )
                    else:
                        brincos_na_planilha[brinco_numero] = numero_linha
                except ValueError as erro:
                    erros_da_linha.append(str(erro))

            nome_bruto = dados_linha.get('nome')
            nome = str(nome_bruto).strip() if nome_bruto is not None else ''
            if not nome:
                erros_da_linha.append('Nome do boi é obrigatório.')
            elif len(nome) > 100:
                erros_da_linha.append('Nome do boi excede o limite máximo de 100 caracteres.')

            raca_bruta = dados_linha.get('raca')
            raca_obj = None
            if raca_bruta is None or str(raca_bruta).strip() == '':
                erros_da_linha.append('Raça é obrigatória.')
            else:
                try:
                    raca_obj = racas_por_id.get(parse_inteiro(raca_bruta))
                except ValueError:
                    pass
                if not raca_obj:
                    raca_obj = racas_por_nome.get(normalizar_cabecalho(raca_bruta))
                if not raca_obj:
                    racas_disponiveis = ', '.join(raca.name for raca in racas)
                    erros_da_linha.append(
                        f"Raça '{raca_bruta}' não encontrada. Raças disponíveis: {racas_disponiveis}."
                    )

            situacao_bruta = dados_linha.get('situacao')
            ativo = True
            if situacao_bruta is not None and str(situacao_bruta).strip():
                situacao = normalizar_cabecalho(situacao_bruta)
                if situacao not in MAPA_SITUACAO:
                    erros_da_linha.append(
                        f"Situação '{situacao_bruta}' inválida. Informe Ativo ou Inativo."
                    )
                else:
                    ativo = MAPA_SITUACAO[situacao]

            if erros_da_linha:
                relatorio_erros.append({
                    'linha': numero_linha,
                    'brinco': brinco_numero if brinco_numero is not None else str(brinco_bruto or ''),
                    'nome': nome,
                    'erros': erros_da_linha,
                })
                continue

            sexos_ancestrais_importados.update(candidatos_genealogia_linha)
            boi = Bull(
                name=nome,
                breed=raca_obj,
                register_number=brinco_numero,
                active=ativo,
                **genealogia,
            )
            bois_para_criar.append(boi)
            relatorio_sucessos.append({
                'linha': numero_linha,
                'brinco': brinco_numero,
                'nome': nome,
                'raca': raca_obj.name,
                'ativo': ativo,
                'genealogia': genealogia,
            })

        if abortar_em_erro and relatorio_erros:
            return Response(
                {
                    'sucesso': False,
                    'mensagem': f'Importação abortada: {len(relatorio_erros)} linha(s) possuem inconsistências.',
                    'total_linhas': len(linhas_dados),
                    'importados': 0,
                    'erros': relatorio_erros,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        total_salvos = 0
        total_ancestrais_cadastrados = 0
        genealogias_importadas = [
            {
                campo: getattr(boi, campo)
                for campo in SEXO_POR_CAMPO_GENEALOGIA
            }
            for boi in bois_para_criar
        ]
        animais_importados = [
            (boi.register_number, "M")
            for boi in bois_para_criar
        ]
        if dry_run:
            try:
                total_ancestrais_cadastrados = cadastrar_ancestrais_genealogicos(
                    genealogias_importadas,
                    animais_importados,
                    dry_run=True,
                )
            except ValueError as erro:
                return Response(
                    {"sucesso": False, "mensagem": str(erro), "total_importados": 0},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        if not dry_run and bois_para_criar:
            try:
                with transaction.atomic():
                    total_ancestrais_cadastrados = cadastrar_ancestrais_genealogicos(
                        genealogias_importadas,
                        animais_importados,
                    )
                    Bull.objects.bulk_create(bois_para_criar, batch_size=500)
                total_salvos = len(bois_para_criar)
            except ValueError as erro:
                return Response(
                    {"sucesso": False, "mensagem": str(erro), "total_importados": 0},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            except IntegrityError:
                return Response(
                    {
                        'sucesso': False,
                        'mensagem': 'Conflito ao salvar a importação (possível brinco duplicado). Nenhum registro foi salvo; atualize os dados e tente novamente.',
                        'total_importados': 0,
                    },
                    status=status.HTTP_409_CONFLICT,
                )
        elif dry_run:
            total_salvos = len(bois_para_criar)

        mensagem = (
            f'[Simulação] {total_salvos} boi(s) validado(s) com sucesso.'
            if dry_run else
            f'{total_salvos} boi(s) cadastrado(s) com sucesso via importação.'
        )
        if relatorio_erros:
            mensagem += f' {len(relatorio_erros)} linha(s) tiveram erros e foram ignoradas.'

        return Response(
            {
                'sucesso': len(relatorio_erros) == 0,
                'dry_run': dry_run,
                'mensagem': mensagem,
                'total_linhas_processadas': len(linhas_dados),
                'total_importados': total_salvos,
                'total_ancestrais_cadastrados': total_ancestrais_cadastrados,
                'total_falhas': len(relatorio_erros),
                'erros': relatorio_erros,
                'exemplos_importados': relatorio_sucessos[:10],
            },
            status=status.HTTP_201_CREATED if total_salvos > 0 and not dry_run else status.HTTP_200_OK,
        )

    def _gerar_modelo_xlsx(self):
        racas = list(Breed.objects.all()[:2])
        raca_1 = racas[0].name if racas else 'Holandesa'
        raca_2 = racas[1].name if len(racas) > 1 else raca_1
        dados_exemplo = [
            {
                'numero_do_brinco': 3001,
                'brinco_pai': 1200,
                'brinco_mae': 1300,
                'nome': 'Touro 01',
                'raca': raca_1,
                'situacao': 'Ativo',
            },
            {
                'numero_do_brinco': 3002,
                'nome': 'Touro 02',
                'raca': raca_2,
                'situacao': 'Ativo',
            },
        ]
        buffer = criar_workbook_importacao(
            titulo_aba='Cadastro de Bois',
            campos=CAMPOS_BOI,
            dados_linhas=dados_exemplo,
            cor_cabecalho=HEADER_FILL_PRIMARY,
        )
        response = HttpResponse(
            buffer.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = 'attachment; filename="modelo_importacao_bois.xlsx"'
        return response
