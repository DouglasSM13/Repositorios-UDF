"""Grava os Termos de Uso (Contrato de Usuário Final) no DSpace.

Uso: python3 aplicar-termos.py <termos.html> --api URL --email EMAIL --senha SENHA

O texto vai para o metadado dc.rights do objeto Site. Substitui o texto anterior;
pode ser executado de novo após editar o arquivo.
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

# O Site guarda um único valor em dc.rights (cada "add" substitui o anterior), e a
# interface mostra o texto do idioma atual ou, na falta dele, o marcado como "en".
# Marcado como "en", o texto em português aparece em qualquer idioma da interface.
IDIOMA = "en"


class Api:
    """Cliente mínimo da API REST do DSpace (login com proteção CSRF)."""

    def __init__(self, base):
        self.base = base.rstrip("/") + "/api"
        self.csrf = None
        self.cookie = None
        self.token = None

    def _guardar_csrf(self, resp):
        # Cookie tratado à mão: com dspace.server.url em https, o cookie vem marcado
        # como Secure e um cookiejar não o reenviaria para http://localhost.
        token = resp.headers.get("DSPACE-XSRF-TOKEN")
        if token:
            self.csrf = token
        for valor in resp.headers.get_all("Set-Cookie") or []:
            m = re.match(r"(DSPACE-XSRF-COOKIE=[^;]+)", valor)
            if m:
                self.cookie = m.group(1)

    def pedir(self, metodo, caminho, dados=None, tipo="application/json"):
        cabecalhos = {"Accept": "application/json"}
        if self.csrf:
            cabecalhos["X-XSRF-TOKEN"] = self.csrf
        if self.cookie:
            cabecalhos["Cookie"] = self.cookie
        if self.token:
            cabecalhos["Authorization"] = self.token
        if dados is not None:
            cabecalhos["Content-Type"] = tipo
        req = urllib.request.Request(self.base + caminho, data=dados, headers=cabecalhos, method=metodo)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                self._guardar_csrf(resp)
                corpo = resp.read()
                return resp, (json.loads(corpo) if corpo else None)
        except urllib.error.HTTPError as e:
            sys.exit(f"Erro {e.code} em {metodo} {caminho}: {e.read().decode('utf-8', 'replace')[:300]}")
        except OSError as e:
            sys.exit(f"Não foi possível acessar {self.base}: {e}")

    def login(self, email, senha):
        self.pedir("GET", "")
        dados = urllib.parse.urlencode({"user": email, "password": senha}).encode()
        resp, _ = self.pedir("POST", "/authn/login", dados, "application/x-www-form-urlencoded")
        self.token = resp.headers.get("Authorization")
        if not self.token:
            sys.exit("Login falhou: verifique e-mail e senha do administrador.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arquivo")
    ap.add_argument("--api", required=True, help="ex.: https://repositorio.udf.edu.br/server")
    ap.add_argument("--email", required=True)
    ap.add_argument("--senha", required=True)
    args = ap.parse_args()

    with open(args.arquivo, encoding="utf-8") as f:
        texto = re.sub(r"<!--.*?-->", "", f.read(), flags=re.S).strip()
    if "@@" in texto:
        sys.exit("O arquivo ainda tem marcadores @@...@@: gere-o a partir do modelo com os valores do udf.env.")

    api = Api(args.api)
    api.login(args.email, args.senha)
    _, sites = api.pedir("GET", "/core/sites")
    site = sites["_embedded"]["sites"][0]

    operacoes = []
    if site["metadata"].get("dc.rights"):
        operacoes.append({"op": "remove", "path": "/metadata/dc.rights"})
    operacoes.append({"op": "add", "path": "/metadata/dc.rights",
                      "value": [{"value": texto, "language": IDIOMA}]})
    api.pedir("PATCH", f"/core/sites/{site['id']}", json.dumps(operacoes).encode())
    print(f"Termos de Uso gravados no DSpace ({len(texto)} caracteres).")


if __name__ == "__main__":
    main()
