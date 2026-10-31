"""Etapa 1: lê os PDFs dos TCCs e gera a planilha de metadados para a biblioteca revisar.

Uso: python etapa1_extrair.py <pasta-com-os-pdfs> <planilha-de-saida.xlsx>

A extração é automática e aproximada (folha de rosto, folha de aprovação, resumo):
cada linha precisa ser conferida antes da importação.
"""
import argparse
import datetime
import re
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from pypdf import PdfReader

from comum import (ABA_DADOS, ABA_LISTAS, COLUNAS, LISTAS_FIXAS, SEP,
                   carregar_vocabularios, formatar_nome, sem_acento)

PAGINAS_LIDAS = 10
ANO_ATUAL = datetime.date.today().year
LINHAS_EXTRAS = 300  # linhas com validação além das preenchidas (para inclusões manuais)
MESES = {m: i for i, m in enumerate(
    ["janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho",
     "agosto", "setembro", "outubro", "novembro", "dezembro"], start=1)}

# Títulos acadêmicos removidos dos nomes ("Prof. Dr. João" -> "João")
TITULOS = r"prof(?:essor|essora|a|ª)?|dr(?:a|ª)?|doutor(?:a)?|me|ma|m\.\s?sc|msc|mestre|esp|especialista"
RE_TITULOS = re.compile(rf"^(?:(?:{TITULOS})(?:\.|\s)\s*)+", re.I)

GATILHO_ROSTO = re.compile(r"trabalho de conclus|monografia apresentad|apresentad[oa] (?:ao|à|a)\b|requisito parcial", re.I)
# Linhas de cabeçalho institucional, cidade e ano (ancoradas: títulos podem citar "Brasília", "universidade"...)
INSTITUCIONAL = re.compile(r"^(?:centro universit|universidade|faculdade|udf\b|curso\b|escola de)|"
                           r"^(?:bras[ií]lia|distrito federal)(?:\s*[-–,/]\s*(?:df|\d{4}))?$|^\d{4}$|^df$", re.I)
TEXTO_MINIMO = 50  # abaixo disso o PDF é provavelmente uma imagem escaneada
NAO_NOME = {"para", "com", "sobre", "em", "no", "na", "nos", "nas", "um", "uma", "o", "a", "os", "as",
            "ao", "aos", "à", "às", "por", "entre", "como", "sua", "seu", "suas", "seus", "x"}

PREENCHIMENTO = {
    "revisado": "não",
    "idioma": "Português",
    "licenca": "Todos os direitos reservados",
    "acesso": "restrito",
}


# ----------------------------------------------------------------- leitura do PDF

def normalizar(texto):
    texto = (texto or "").replace("\r", "")
    texto = re.sub(r"[ \t ]+", " ", texto)
    return "\n".join(linha.strip() for linha in texto.split("\n"))


def paragrafo(texto):
    """Junta as linhas de um bloco num parágrafo, desfazendo hifenização de fim de linha."""
    texto = re.sub(r"-\n(?=[a-zà-ú])", "", texto)
    return re.sub(r"\s+", " ", texto).strip()


def extrair_texto(pagina):
    # O modo "layout" mantém as linhas como no papel; sem ele, PDFs do Google Docs
    # saem com uma palavra por linha.
    try:
        return pagina.extract_text(extraction_mode="layout")
    except Exception:
        return pagina.extract_text()


def ler_pdf(caminho):
    leitor = PdfReader(str(caminho))
    paginas = []
    for pagina in leitor.pages[:PAGINAS_LIDAS]:
        try:
            paginas.append(normalizar(extrair_texto(pagina)))
        except Exception:  # página corrompida não deve parar a planilha toda
            paginas.append("")
    return paginas, (leitor.metadata or {})


# ----------------------------------------------------------------- heurísticas

def sem_matricula(linha):
    """'MARIA SILVA - 30415837' -> 'MARIA SILVA'"""
    return re.sub(r"\s*[-–—]?\s*\d{5,}\s*$", "", linha).strip()


def limpar_nome(linha, minimo=2):
    linha = RE_TITULOS.sub("", sem_matricula(linha))
    linha = re.split(r"\s[–—-]\s|\(|\s/\s", linha)[0]
    linha = linha.strip(" .,;:")
    palavras = linha.split()
    if not minimo <= len(palavras) <= 8 or not all(re.fullmatch(r"[A-Za-zÀ-ÖØ-öø-ÿ'’.-]+", p) for p in palavras):
        return ""
    return linha


def parece_nome(linha):
    palavras = linha.split()
    if not 2 <= len(palavras) <= 6 or ":" in linha:
        return False
    for p in palavras:
        if p.lower() in NAO_NOME or not re.fullmatch(r"[A-Za-zÀ-ÖØ-öø-ÿ'’-]+", p):
            return False
        if not (p[0].isupper() or p.lower() in {"da", "de", "do", "das", "dos", "e"}):
            return False
    return True


def ajustar_titulo(titulo, notas):
    titulo = re.sub(r"\s+", " ", titulo).strip(" .")
    letras = [c for c in titulo if c.isalpha()]
    if letras and all(c.isupper() for c in letras):
        titulo = titulo.lower()
        titulo = titulo[:1].upper() + titulo[1:]
        notas.append("título estava em MAIÚSCULAS: conferir siglas e nomes próprios")
    return titulo


def achar_titulo_autores(paginas, meta, notas):
    for pagina in paginas[:4]:
        linhas = [l for l in pagina.split("\n") if l]
        idx = next((i for i, l in enumerate(linhas) if GATILHO_ROSTO.search(l)), None)
        if idx is None or idx < 2:
            continue
        autores, titulo = [], []
        for linha in (sem_matricula(l) for l in linhas[:idx] if not INSTITUCIONAL.search(l)):
            if not titulo and parece_nome(linha):
                autores.append(formatar_nome(linha))
            else:
                titulo.append(linha)
        if titulo:
            return ajustar_titulo(" ".join(titulo), notas), autores
    # Sem folha de rosto reconhecível: usa as propriedades do PDF
    titulo = str(meta.get("/Title") or "").strip()
    autor = str(meta.get("/Author") or "").strip()
    if titulo or autor:
        notas.append("título/autor vindos das propriedades do PDF")
    autores = [formatar_nome(a) for a in re.split(r";|\se\s", autor) if a.strip()]
    return ajustar_titulo(titulo, notas) if titulo else "", autores


def achar_pessoas(linhas, rotulo):
    """Nomes após 'Orientador: ...' (na mesma linha ou na seguinte), na ordem em que aparecem."""
    nomes = []
    for i, linha in enumerate(linhas):
        m = re.match(rf"^{rotulo}\s*(?:\(a\))?\s*[:\-–]?\s*(.*)$", linha, re.I)
        if not m:
            continue
        nome = limpar_nome(m.group(1), minimo=1)  # na linha do rótulo, aceita até nome incompleto
        if not nome and i + 1 < len(linhas):
            nome = limpar_nome(linhas[i + 1])
        if nome and formatar_nome(nome) not in nomes:
            nomes.append(formatar_nome(nome))
    return nomes


def achar_pessoa(linhas, rotulo, papel, notas):
    """Primeiro nome encontrado; avisa se outras páginas trazem nomes diferentes."""
    nomes = achar_pessoas(linhas, rotulo)
    if len(nomes) > 1:
        notas.append(f"{papel} diferente em outra página: {' / '.join(nomes)}")
    return nomes[0] if nomes else ""


def achar_banca(linhas, excluir):
    """Nomes listados após 'BANCA EXAMINADORA' (folha de aprovação), exceto orientadores."""
    inicio = next((i for i, l in enumerate(linhas) if re.search(r"banca examinadora", l, re.I)), None)
    if inicio is None:
        return []
    membros = []
    for linha in linhas[inicio + 1:inicio + 25]:
        if re.search(r"orientador", linha, re.I) or not RE_TITULOS.match(linha):
            continue
        nome = limpar_nome(linha)
        if nome:
            nome = formatar_nome(nome)
            if nome not in excluir and nome not in membros:
                membros.append(nome)
    return membros[:5]


def achar_data(paginas):
    texto = sem_acento("\n".join(paginas[:4]))
    m = re.search(r"aprovad[oa]\s+em\s*:?\s*(\d{1,2})\s*(?:/|de)\s*(\d{1,2}|[a-z]+)\s*(?:/|de)\s*(\d{4})", texto)
    if m:
        dia, mes, ano = int(m.group(1)), m.group(2), int(m.group(3))
        mes = int(mes) if mes.isdigit() else MESES.get(mes, 0)
        try:
            return datetime.date(ano, mes, dia).isoformat()
        except ValueError:
            pass
    for pagina in paginas[:2]:
        anos = [int(a) for a in re.findall(r"\b(19[89]\d|20\d\d)\b", pagina) if int(a) <= ANO_ATUAL]
        if anos:
            return str(anos[-1])
    return ""


def achar_curso(paginas, cursos):
    texto = re.sub(r"\s+", " ", sem_acento("\n".join(paginas[:4])))
    for exibido, gravado in cursos:
        nome = re.escape(sem_acento(exibido))
        if re.search(r"(?:curso\s+(?:superior\s+)?(?:de\s+)?(?:graduacao\s+|bacharelado\s+|licenciatura\s+)?"
                     rf"(?:em\s+)?|(?:bacharel|licenciad[oa]|tecnologo)\s+em\s+){nome}\b", texto):
            return gravado
    candidatos = [g for e, g in cursos if re.search(rf"\b{re.escape(sem_acento(e))}\b", texto)]
    return candidatos[0] if len(candidatos) == 1 else ""


def achar_secao(texto, titulo_re, rotulo_chaves):
    """Resumo/abstract e suas palavras-chave."""
    for m in re.finditer(rf"(?im)^{titulo_re}$", texto):
        resto = texto[m.end():]
        fim = re.search(rotulo_chaves, resto, re.I)
        corpo = resto[:fim.start()] if fim else resto[:3000]
        if re.search(r"\.{4,}", corpo[:300]):  # é o sumário, não a seção
            continue
        corpo = paragrafo(corpo)
        if len(corpo) < 150:
            continue
        chaves = []
        if fim:
            bloco = []
            for linha in resto[fim.end():].split("\n")[:4]:
                if not linha or (linha.isupper() and len(linha) > 3):
                    break
                bloco.append(linha)
            chaves = [c.strip(" .") for c in re.split(r"[;.,]|\s[–-]\s", " ".join(bloco))]
            chaves = [c for c in chaves if 1 < len(c) < 80]
        return corpo, chaves
    return "", []


def extrair(caminho, vocab):
    linha = {chave: "" for chave, *_ in COLUNAS}
    linha.update(PREENCHIMENTO)
    linha["arquivo"] = caminho.name
    linha["tipo"] = vocab["tipos"][0][0]

    try:
        paginas, meta = ler_pdf(caminho)
    except Exception as e:
        linha["extracao"] = f"ERRO ao ler o PDF ({e.__class__.__name__}): preencher manualmente"
        return linha
    notas = []
    if sum(len(p) for p in paginas) < TEXTO_MINIMO:
        titulo, autores = achar_titulo_autores([], meta, notas)
        linha["titulo"], linha["autores"] = titulo, f" {SEP} ".join(autores)
        linha["extracao"] = "; ".join(["SEM TEXTO (PDF escaneado?): preencher manualmente ou aplicar OCR"] + notas)
        return linha

    linhas = [l for p in paginas[:4] for l in p.split("\n") if l]
    titulo, autores = achar_titulo_autores(paginas, meta, notas)
    linha["titulo"] = titulo
    linha["autores"] = f" {SEP} ".join(autores)
    linha["orientador"] = achar_pessoa(linhas, r"orientador(?:a)?", "orientador", notas)
    linha["coorientador"] = achar_pessoa(linhas, r"co-?\s?orientador(?:a)?", "coorientador", notas)
    excluir = {linha["orientador"], linha["coorientador"]}
    linha["banca"] = f" {SEP} ".join(achar_banca(linhas, excluir))
    linha["data"] = achar_data(paginas)
    linha["curso"] = achar_curso(paginas, vocab["cursos"])

    texto = "\n".join(paginas)
    resumo, palavras = achar_secao(texto, r"resumo", r"palavras?[\s-]?chaves?\s*:")
    abstract, keywords = achar_secao(texto, r"abstract", r"key[\s-]?words?\s*:")
    linha["resumo"], linha["palavras"] = resumo, f" {SEP} ".join(palavras)
    linha["abstract"], linha["keywords"] = abstract, f" {SEP} ".join(keywords)
    if abstract and not linha["titulo_alt"]:
        notas.append("há abstract: confira se existe título em inglês")

    faltando = [cab for chave, cab, _, obrig, _ in COLUNAS
                if obrig and chave not in ("revisado", "autorizacao") and not linha[chave]]
    situacao = "OK" if not faltando else "Conferir: " + ", ".join(c.split(" (")[0].split(":")[0] for c in faltando)
    linha["extracao"] = "; ".join([situacao] + notas)
    return linha


# ----------------------------------------------------------------- planilha

LEIA_ME = """Planilha de migração do acervo de TCCs da UDF

COMO PREENCHER
1. Cada linha da aba "TCCs" corresponde a um PDF. Os campos foram preenchidos automaticamente
   a partir do texto do PDF e PRECISAM ser conferidos com o documento aberto.
2. Células amarelas: campo obrigatório vazio.
3. Coluna "Extração automática": indica o que o programa não encontrou ou precisa de atenção.
4. Vários valores na mesma célula (autores, banca, palavras-chave): separe com ||
   Ex.: Silva, Maria || Souza, João
5. Nomes de pessoas sempre no formato "Sobrenome, Nome".
6. Data de defesa: AAAA, AAAA-MM ou AAAA-MM-DD (ex.: 2023 ou 2023-11-28).
7. Curso, Tipo, Idioma, Área CNPq, Licença, Autorização e Acesso: escolha na lista da célula.

DIREITOS AUTORAIS
- "Autorização do autor?" = sim somente se houver termo de autorização assinado.
- Sem autorização, o "Acesso ao PDF" deve ser "restrito": o TCC aparece no repositório
  (título, autor, resumo), mas o PDF fica visível apenas para administradores.

QUANDO TERMINAR UMA LINHA
- Mude "Revisado?" para "sim". Somente linhas revisadas são importadas.
- Não altere os cabeçalhos nem os nomes dos arquivos PDF.
"""


def salvar_planilha(linhas, vocab, destino):
    wb = Workbook()
    leia = wb.active
    leia.title = "LEIA-ME"
    for i, texto in enumerate(LEIA_ME.split("\n"), start=1):
        leia.cell(row=i, column=1, value=texto).font = Font(bold=(i == 1), size=13 if i == 1 else 11)
    leia.column_dimensions["A"].width = 110

    ws = wb.create_sheet(ABA_DADOS)
    listas = wb.create_sheet(ABA_LISTAS)
    listas.sheet_state = "hidden"
    wb.active = 1

    cabecalho = Font(bold=True, color="FFFFFF")
    fundo = PatternFill("solid", fgColor="003A70")
    for col, (chave, titulo, largura, obrig, _) in enumerate(COLUNAS, start=1):
        celula = ws.cell(row=1, column=col, value=titulo + (" *" if obrig else ""))
        celula.font, celula.fill = cabecalho, fundo
        celula.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(col)].width = largura
    ws.row_dimensions[1].height = 45
    ws.freeze_panes = "D2"

    topo = Alignment(wrap_text=True, vertical="top")
    for r, linha in enumerate(linhas, start=2):
        for col, (chave, *_rest) in enumerate(COLUNAS, start=1):
            celula = ws.cell(row=r, column=col, value=linha[chave] or None)
            celula.alignment = topo
            if chave == "data":
                celula.number_format = "@"  # evita o Excel converter "2023-11" em data

    ultima = len(linhas) + 1 + LINHAS_EXTRAS
    for r in range(len(linhas) + 2, ultima + 1):
        ws.cell(row=r, column=[c[0] for c in COLUNAS].index("data") + 1).number_format = "@"

    # Listas suspensas (valores guardados na aba oculta "listas")
    col_lista = 0
    for col, (chave, _, _, _, nome_lista) in enumerate(COLUNAS, start=1):
        if not nome_lista:
            continue
        valores = LISTAS_FIXAS.get(nome_lista) or [exibido for exibido, _ in vocab[nome_lista]]
        col_lista += 1
        letra_lista = get_column_letter(col_lista)
        listas.cell(row=1, column=col_lista, value=nome_lista)
        for i, valor in enumerate(valores, start=2):
            listas.cell(row=i, column=col_lista, value=valor)
        dv = DataValidation(type="list", allow_blank=True,
                            formula1=f"={ABA_LISTAS}!${letra_lista}$2:${letra_lista}${len(valores) + 1}",
                            showErrorMessage=True, errorTitle="Valor inválido",
                            error="Escolha um valor da lista.")
        letra = get_column_letter(col)
        dv.add(f"{letra}2:{letra}{ultima}")
        ws.add_data_validation(dv)

    # Obrigatório vazio em amarelo
    amarelo = PatternFill("solid", fgColor="FFF2A8")
    for col, (_, _, _, obrig, _) in enumerate(COLUNAS, start=1):
        if obrig:
            letra = get_column_letter(col)
            ws.conditional_formatting.add(
                f"{letra}2:{letra}{ultima}",
                FormulaRule(formula=[f'AND($A2<>"",LEN(TRIM({letra}2))=0)'], fill=amarelo))

    wb.save(destino)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta_pdfs", type=Path)
    ap.add_argument("planilha", type=Path)
    args = ap.parse_args()

    if not args.pasta_pdfs.is_dir():
        sys.exit(f"Pasta não encontrada: {args.pasta_pdfs}")
    if args.planilha.exists():
        sys.exit(f"A planilha {args.planilha} já existe. Escolha outro nome para não sobrescrever a revisão.")

    pdfs = sorted(p for p in args.pasta_pdfs.iterdir() if p.suffix.lower() == ".pdf")
    if not pdfs:
        sys.exit("Nenhum PDF encontrado na pasta.")

    vocab = carregar_vocabularios()
    linhas = []
    for i, pdf in enumerate(pdfs, start=1):
        linha = extrair(pdf, vocab)
        linhas.append(linha)
        print(f"[{i}/{len(pdfs)}] {pdf.name}: {linha['extracao']}")

    salvar_planilha(linhas, vocab, args.planilha)
    ok = sum(1 for l in linhas if l["extracao"].startswith("OK"))
    print(f"\nPlanilha gerada: {args.planilha}")
    print(f"{len(linhas)} PDFs | {ok} com todos os campos encontrados | {len(linhas) - ok} para completar")


if __name__ == "__main__":
    main()
