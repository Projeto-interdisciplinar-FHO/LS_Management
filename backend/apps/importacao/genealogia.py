from django.db import IntegrityError

from apps.herd.cattle.models import Bull, Cow
from apps.importacao.models import GenealogicalAnimal
from apps.importacao.excel_utils import parse_inteiro


SEXO_POR_CAMPO_GENEALOGIA = {
    "brinco_pai": "M",
    "brinco_mae": "F",
    "brinco_avo_paterno": "M",
    "brinco_avo_paterna": "F",
    "brinco_avo_materno": "M",
    "brinco_avo_materna": "F",
    "brinco_bisavo_pai_avo_paterno": "M",
    "brinco_bisavo_mae_avo_paterno": "F",
    "brinco_bisavo_pai_avo_paterna": "M",
    "brinco_bisavo_mae_avo_paterna": "F",
    "brinco_bisavo_pai_avo_materno": "M",
    "brinco_bisavo_mae_avo_materno": "F",
    "brinco_bisavo_pai_avo_materna": "M",
    "brinco_bisavo_mae_avo_materna": "F",
}


def coletar_brincos(linhas_dados, indice_para_campo, campos):
    indices = [
        indice
        for indice, campo in indice_para_campo.items()
        if campo in campos
    ]
    brincos = set()
    for _, linha in linhas_dados:
        for indice in indices:
            valor = linha[indice] if indice < len(linha) else None
            if valor is None or str(valor).strip() == "":
                continue
            try:
                brincos.add(parse_inteiro(valor, positivo=True))
            except ValueError:
                continue
    return brincos


def carregar_sexos_genealogicos(brincos):
    brincos = set(brincos)
    sexos = {}
    registros = (
        (Cow.objects.filter(register_number__in=brincos), "F"),
        (Bull.objects.filter(register_number__in=brincos), "M"),
    )
    for queryset, sexo in registros:
        for brinco in queryset.values_list("register_number", flat=True):
            sexos.setdefault(brinco, set()).add(sexo)

    for brinco, sexo in GenealogicalAnimal.objects.filter(
        register_number__in=brincos
    ).values_list("register_number", "sex"):
        sexos.setdefault(brinco, set()).add(sexo)
    return sexos


def validar_genealogia_linha(genealogia, sexos_conhecidos, sexos_na_importacao):
    erros = []
    novos_candidatos = {}

    for campo, sexo_esperado in SEXO_POR_CAMPO_GENEALOGIA.items():
        brinco = genealogia.get(campo)
        if brinco is None:
            continue

        sexos_cadastrados = sexos_conhecidos.get(brinco, set())
        if len(sexos_cadastrados) > 1:
            erros.append(
                f"O brinco genealógico {brinco} está cadastrado com sexos conflitantes."
            )
            continue
        if sexos_cadastrados and sexo_esperado not in sexos_cadastrados:
            sexo_cadastrado = next(iter(sexos_cadastrados))
            descricao = "macho" if sexo_cadastrado == "M" else "fêmea"
            sexo_campo = "masculino" if sexo_esperado == "M" else "feminino"
            erros.append(
                f"O brinco genealógico {brinco} está cadastrado como {descricao}, "
                f"mas foi informado em um campo {sexo_campo}."
            )
            continue

        sexo_importado = novos_candidatos.get(
            brinco,
            sexos_na_importacao.get(brinco),
        )
        if sexo_importado and sexo_importado != sexo_esperado:
            erros.append(
                f"O brinco genealógico {brinco} foi informado para sexos diferentes "
                "nesta planilha."
            )
        elif not sexos_cadastrados and not sexo_importado:
            novos_candidatos[brinco] = sexo_esperado

    return erros, novos_candidatos if not erros else {}


def cadastrar_ancestrais_genealogicos(genealogias, animais_importados=(), dry_run=False):
    candidatos = {}
    for genealogia in genealogias:
        for campo, sexo in SEXO_POR_CAMPO_GENEALOGIA.items():
            brinco = genealogia.get(campo)
            if brinco is None:
                continue
            sexo_anterior = candidatos.setdefault(brinco, sexo)
            if sexo_anterior != sexo:
                raise ValueError(
                    f"O brinco genealógico {brinco} foi informado para sexos diferentes."
                )

    brincos_importados = dict(animais_importados)
    vacas_existentes = set(Cow.objects.values_list("register_number", flat=True))
    bois_existentes = set(Bull.objects.values_list("register_number", flat=True))
    brincos_consultados = set(candidatos) | set(brincos_importados)
    ancestrais_existentes = {
        animal.register_number: animal
        for animal in GenealogicalAnimal.objects.filter(
            register_number__in=brincos_consultados
        )
    }

    for brinco, sexo in brincos_importados.items():
        if brinco in vacas_existentes or brinco in bois_existentes:
            raise ValueError(f"O brinco {brinco} já está cadastrado em outro tipo de bovino.")
        ancestral = ancestrais_existentes.get(brinco)
        if ancestral:
            if ancestral.sex != sexo:
                raise ValueError(
                    f"O brinco {brinco} já está cadastrado como "
                    f"{ancestral.get_sex_display()} e não pode ser importado com outro sexo."
                )
            if not dry_run:
                ancestral.delete()

    novos = 0
    for brinco, sexo in candidatos.items():
        sexo_importado = brincos_importados.get(brinco)
        if sexo_importado:
            if sexo_importado != sexo:
                raise ValueError(
                    f"O brinco genealógico {brinco} conflita com o sexo do animal importado."
                )
            continue

        if brinco in vacas_existentes and brinco in bois_existentes:
            raise ValueError(
                f"O brinco genealógico {brinco} está duplicado como vaca e touro."
            )
        if brinco in vacas_existentes:
            if sexo != "F":
                raise ValueError(
                    f"O brinco genealógico {brinco} está cadastrado como fêmea, "
                    "mas foi informado em um campo masculino."
                )
            continue
        if brinco in bois_existentes:
            if sexo != "M":
                raise ValueError(
                    f"O brinco genealógico {brinco} está cadastrado como macho, "
                    "mas foi informado em um campo feminino."
                )
            continue

        ancestral = ancestrais_existentes.get(brinco)
        if ancestral:
            if ancestral.sex != sexo:
                raise ValueError(
                    f"O brinco genealógico {brinco} já está cadastrado com sexo incompatível."
                )
            continue

        if not dry_run:
            try:
                GenealogicalAnimal.objects.create(register_number=brinco, sex=sexo)
            except IntegrityError:
                raise ValueError(
                    f"O brinco genealógico {brinco} foi cadastrado simultaneamente. "
                    "Tente novamente."
                )
        novos += 1

    return novos
