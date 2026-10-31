"""Definições compartilhadas pelo kit de migração do acervo de TCCs."""
import re
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FORMULARIOS = RAIZ / "backend" / "submission-forms.xml"

SEP = "||"  # separa valores múltiplos numa célula (autores, palavras-chave...)
ABA_DADOS = "TCCs"
ABA_LISTAS = "listas"

# (chave, cabeçalho na planilha, largura, obrigatório, lista de valores)
COLUNAS = [
    ("arquivo", "Arquivo PDF", 30, True, None),
    ("extracao", "Extração automática", 30, False, None),
    ("revisado", "Revisado?", 11, True, "simnao"),
    ("titulo", "Título", 50, True, None),
    ("titulo_alt", "Título em outro idioma", 40, False, None),
    ("autores", "Autor(es): Sobrenome, Nome || ...", 35, True, None),
    ("orientador", "Orientador(a): Sobrenome, Nome", 30, True, None),
    ("coorientador", "Coorientador(a)", 25, False, None),
    ("banca", "Banca: Sobrenome, Nome || ...", 35, False, None),
    ("data", "Data de defesa (AAAA, AAAA-MM ou AAAA-MM-DD)", 18, True, None),
    ("curso", "Curso", 28, True, "cursos"),
    ("tipo", "Tipo", 30, True, "tipos"),
    ("idioma", "Idioma", 14, True, "idiomas"),
    ("resumo", "Resumo", 60, True, None),
    ("abstract", "Abstract", 50, False, None),
    ("palavras", "Palavras-chave (separe com ||)", 35, True, None),
    ("keywords", "Keywords (separe com ||)", 30, False, None),
    ("area", "Área CNPq", 26, False, "areas_cnpq"),
    ("licenca", "Licença de uso", 40, True, "licencas"),
    ("autorizacao", "Autorização do autor?", 14, True, "simnao"),
    ("acesso", "Acesso ao PDF", 14, True, "acesso"),
    ("obs", "Observações da revisão", 35, False, None),
]
LISTAS_FIXAS = {"simnao": ["sim", "não"], "acesso": ["aberto", "restrito"]}

PARTICULAS = {"da", "de", "do", "das", "dos", "e", "di", "du", "del", "van", "von"}
SUFIXOS = {"junior", "júnior", "filho", "neto", "sobrinho", "jr", "jr."}


def sem_acento(texto):
    """Minúsculas sem acentos, para comparações tolerantes."""
    decomposto = unicodedata.normalize("NFD", texto or "")
    return "".join(c for c in decomposto if unicodedata.category(c) != "Mn").lower()


def carregar_vocabularios():
    """Lê as listas de backend/submission-forms.xml: {nome: [(exibido, gravado), ...]}."""
    vocab = {}
    for vp in ET.parse(FORMULARIOS).getroot().iter("value-pairs"):
        pares = []
        for par in vp.iter("pair"):
            exibido = (par.findtext("displayed-value") or "").strip()
            gravado = (par.findtext("stored-value") or "").strip()
            if exibido and gravado:
                pares.append((exibido, gravado))
        vocab[vp.get("value-pairs-name")] = pares
    return vocab


def dividir(valor):
    """'a || b' -> ['a', 'b']"""
    return [v.strip() for v in str(valor or "").split(SEP) if v.strip()]


def _capitaliza(palavra):
    if palavra.lower() in PARTICULAS:
        return palavra.lower()
    return "-".join(p[:1].upper() + p[1:].lower() for p in palavra.split("-"))


def formatar_nome(nome):
    """'MARIA DA SILVA SANTOS' -> 'Santos, Maria da Silva' (formato usado pelo DSpace/ABNT)."""
    nome = re.sub(r"\s+", " ", nome or "").strip(" .,;:-–")
    if not nome:
        return ""
    if "," in nome:
        sobrenome, prenome = (p.strip() for p in nome.split(",", 1))
        sobrenome = " ".join(_capitaliza(p) for p in sobrenome.split())
        prenome = " ".join(_capitaliza(p) for p in prenome.split())
        return f"{sobrenome}, {prenome}" if prenome else sobrenome
    partes = [_capitaliza(p) for p in nome.split()]
    if len(partes) == 1:
        return partes[0]
    n = 2 if len(partes) > 2 and partes[-1].lower() in SUFIXOS else 1
    return f"{' '.join(partes[-n:])}, {' '.join(partes[:-n])}"
