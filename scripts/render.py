"""Gera um arquivo a partir de um modelo, trocando @@VARIAVEL@@ por variáveis de ambiente.

Uso: python3 render.py <modelo> <destino> [--properties]

--properties escapa caracteres não-ASCII como \\uXXXX (formato seguro para .cfg do DSpace).
"""
import os
import re
import sys


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    origem, destino = sys.argv[1], sys.argv[2]
    properties = "--properties" in sys.argv[3:]

    with open(origem, encoding="utf-8") as f:
        texto = f.read()

    faltando = set()

    def troca(m):
        nome = m.group(1)
        if nome not in os.environ:
            faltando.add(nome)
            return m.group(0)
        valor = os.environ[nome]
        if properties:
            valor = "".join(c if ord(c) < 128 else "\\u%04x" % ord(c) for c in valor)
        return valor

    texto = re.sub(r"@@([A-Z0-9_]+)@@", troca, texto)
    if faltando:
        sys.exit(f"Variáveis não definidas em udf.env: {', '.join(sorted(faltando))}")

    with open(destino, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)


if __name__ == "__main__":
    main()
