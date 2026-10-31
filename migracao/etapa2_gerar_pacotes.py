"""Etapa 2: converte a planilha revisada em pacotes de importação do DSpace (Simple Archive Format).

Uso: python etapa2_gerar_pacotes.py <planilha.xlsx> <pasta-dos-pdfs> <pasta-de-saida> [--api URL]

Só entram as linhas com "Revisado?" = sim e sem erros. O curso de cada linha é
associado à coleção de mesmo nome, consultada na API do DSpace (--api).
Gera também <pasta-de-saida>-relatorio.csv com a situação de cada linha.
"""
import argparse
import csv
import datetime
import json
import re
import shutil
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from openpyxl import load_workbook

from comum import ABA_DADOS, COLUNAS, LISTAS_FIXAS, carregar_vocabularios, dividir, sem_acento

GRUPO_RESTRITO = "Administrator"


def mapa_valores(pares):
    """Aceita tanto o valor exibido quanto o gravado; devolve o gravado."""
    mapa = {}
    for exibido, gravado in pares:
        mapa[sem_acento(exibido)] = gravado
        mapa[sem_acento(gravado)] = gravado
    return mapa


def buscar_colecoes(api):
    """{nome sem acento: handle} de todas as coleções do DSpace."""
    colecoes, pagina = {}, 0
    while True:
        url = f"{api.rstrip('/')}/api/core/collections?size=100&page={pagina}"
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                dados = json.load(resp)
        except OSError as e:
            sys.exit(f"Não foi possível consultar as coleções em {url}: {e}")
        for col in dados.get("_embedded", {}).get("collections", []):
            colecoes[sem_acento(col["name"]).strip()] = col["handle"]
        pagina += 1
        if pagina >= dados["page"]["totalPages"]:
            return colecoes


def texto(valor):
    if isinstance(valor, datetime.datetime):
        return valor.date().isoformat()
    if isinstance(valor, datetime.date):
        return valor.isoformat()
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return str(valor or "").strip()


def ler_planilha(caminho):
    wb = load_workbook(caminho, data_only=True)
    if ABA_DADOS not in wb.sheetnames:
        sys.exit(f'A planilha não tem a aba "{ABA_DADOS}".')
    ws = wb[ABA_DADOS]
    cabecalhos = [texto(c.value).rstrip(" *") for c in ws[1]]
    esperados = [cab for _, cab, *_ in COLUNAS]
    if cabecalhos[:len(esperados)] != esperados:
        sys.exit("Os cabeçalhos da planilha foram alterados. Use a planilha gerada pela etapa 1.")
    chaves = [c[0] for c in COLUNAS]
    for numero, linha in enumerate(ws.iter_rows(min_row=2, max_col=len(chaves), values_only=True), start=2):
        valores = {k: texto(v) for k, v in zip(chaves, linha)}
        if any(valores.values()):
            yield numero, valores


def validar(v, pasta_pdfs, mapas, colecoes):
    erros = []
    for chave, cab, _, obrig, _ in COLUNAS:
        if obrig and not v[chave]:
            erros.append(f"{cab.split(' (')[0].split(':')[0]} vazio")
    if v["arquivo"] and not (pasta_pdfs / v["arquivo"]).is_file():
        erros.append(f"PDF {v['arquivo']} não encontrado")
    if v["data"] and not re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?", v["data"]):
        erros.append(f"data '{v['data']}' fora do formato AAAA, AAAA-MM ou AAAA-MM-DD")
    for chave in ("autores", "orientador", "coorientador", "banca"):
        for nome in dividir(v[chave]):
            if "," not in nome:
                erros.append(f"nome '{nome}' não está no formato Sobrenome, Nome")
    for chave, lista in (("curso", "cursos"), ("tipo", "tipos"), ("idioma", "idiomas"),
                         ("area", "areas_cnpq"), ("licenca", "licencas")):
        if v[chave] and sem_acento(v[chave]) not in mapas[lista]:
            erros.append(f"{chave} '{v[chave]}' não está na lista")
    for chave, lista in (("autorizacao", "simnao"), ("acesso", "acesso")):
        if v[chave] and v[chave].lower() not in LISTAS_FIXAS[lista]:
            erros.append(f"{chave} '{v[chave]}' inválido")
    if v["autorizacao"].lower() == "não" and v["acesso"].lower() == "aberto":
        erros.append("sem autorização do autor o acesso ao PDF deve ser restrito")
    if v["curso"] and sem_acento(v["curso"]) in mapas["cursos"]:
        curso = sem_acento(mapas["cursos"][sem_acento(v["curso"])])
        if curso not in colecoes:
            erros.append(f"não existe coleção '{v['curso']}' no DSpace")
    return erros


def dublin_core(v, mapas):
    raiz = ET.Element("dublin_core", schema="dc")

    def add(elemento, qualificador, valor, idioma=None):
        if not valor:
            return
        atributos = {"element": elemento, "qualifier": qualificador or "none"}
        if idioma:
            atributos["language"] = idioma
        ET.SubElement(raiz, "dcvalue", atributos).text = valor

    add("title", None, v["titulo"])
    add("title", "alternative", v["titulo_alt"])
    for nome in dividir(v["autores"]):
        add("contributor", "author", nome)
    add("contributor", "advisor", v["orientador"])
    add("contributor", "coadvisor", v["coorientador"])
    for nome in dividir(v["banca"]):
        add("contributor", "referee", nome)
    add("date", "issued", v["data"])
    add("publisher", "course", mapas["cursos"][sem_acento(v["curso"])])
    add("type", None, mapas["tipos"][sem_acento(v["tipo"])])
    add("language", "iso", mapas["idiomas"][sem_acento(v["idioma"])])
    add("description", "abstract", v["resumo"], "pt_BR")
    add("description", "abstract", v["abstract"], "en")
    for palavra in dividir(v["palavras"]):
        add("subject", None, palavra, "pt_BR")
    for palavra in dividir(v["keywords"]):
        add("subject", None, palavra, "en")
    if v["area"]:
        add("subject", "cnpq", mapas["areas_cnpq"][sem_acento(v["area"])])
    add("rights", None, mapas["licencas"][sem_acento(v["licenca"])])
    ET.indent(raiz)
    return ET.ElementTree(raiz)


def gerar_item(destino, v, pasta_pdfs, mapas, colecoes):
    destino.mkdir()
    dublin_core(v, mapas).write(destino / "dublin_core.xml", encoding="utf-8", xml_declaration=True)

    nome_pdf = re.sub(r"[\t\r\n]", " ", v["arquivo"])
    shutil.copy2(pasta_pdfs / v["arquivo"], destino / nome_pdf)
    linha = f"{nome_pdf}\tbundle:ORIGINAL"
    if v["acesso"].lower() == "restrito":
        linha += f"\tpermissions:-r '{GRUPO_RESTRITO}'"
    # newline="\n": o DSpace roda em Linux e leria "\r" como parte do handle no Windows
    (destino / "contents").write_text(linha + "\n", encoding="utf-8", newline="\n")

    curso = sem_acento(mapas["cursos"][sem_acento(v["curso"])])
    (destino / "collections").write_text(colecoes[curso] + "\n", encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("planilha", type=Path)
    ap.add_argument("pasta_pdfs", type=Path)
    ap.add_argument("saida", type=Path)
    ap.add_argument("--api", default="http://localhost:8080/server",
                    help="endereço da API do DSpace (padrão: %(default)s)")
    args = ap.parse_args()

    if args.saida.exists() and any(args.saida.iterdir()):
        sys.exit(f"A pasta {args.saida} já existe e não está vazia. Use uma pasta nova para cada lote.")

    vocab = carregar_vocabularios()
    mapas = {nome: mapa_valores(pares) for nome, pares in vocab.items()}
    colecoes = buscar_colecoes(args.api)

    args.saida.mkdir(parents=True, exist_ok=True)
    relatorio, gerados, vistos = [], 0, set()
    for numero, v in ler_planilha(args.planilha):
        if v["revisado"].lower() != "sim":
            relatorio.append((numero, v["arquivo"], "IGNORADA", "não revisada"))
            continue
        erros = validar(v, args.pasta_pdfs, mapas, colecoes)
        if v["arquivo"] in vistos:
            erros.append("PDF repetido em outra linha")
        if erros:
            relatorio.append((numero, v["arquivo"], "ERRO", "; ".join(erros)))
            continue
        vistos.add(v["arquivo"])
        gerados += 1
        gerar_item(args.saida / f"item_{gerados:04d}", v, args.pasta_pdfs, mapas, colecoes)
        relatorio.append((numero, v["arquivo"], "OK", f"item_{gerados:04d}"))

    arquivo_rel = args.saida.with_name(args.saida.name + "-relatorio.csv")
    with open(arquivo_rel, "w", newline="", encoding="utf-8-sig") as f:
        escritor = csv.writer(f, delimiter=";")
        escritor.writerow(["linha", "arquivo", "situacao", "detalhes"])
        escritor.writerows(relatorio)

    erros = sum(1 for r in relatorio if r[2] == "ERRO")
    ignoradas = sum(1 for r in relatorio if r[2] == "IGNORADA")
    for numero, arquivo, situacao, detalhes in relatorio:
        if situacao == "ERRO":
            print(f"Linha {numero} ({arquivo}): {detalhes}")
    print(f"\n{gerados} pacotes gerados em {args.saida}")
    print(f"{erros} linhas com erro | {ignoradas} não revisadas | relatório: {arquivo_rel}")


if __name__ == "__main__":
    main()
