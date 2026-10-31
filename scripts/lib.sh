#!/usr/bin/env bash
# Funções comuns usadas pelos scripts de instalação.
set -euo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DSPACE_DIR=/dspace
UI_DIR=/dspace-ui
BUILD_DIR=/home/dspace/build

log()  { echo -e "\n\033[1;34m==> $*\033[0m"; }
aviso(){ echo -e "\033[1;33mAVISO: $*\033[0m"; }
erro() { echo -e "\033[1;31mERRO: $*\033[0m" >&2; exit 1; }

precisa_root() { [[ $EUID -eq 0 ]] || erro "Execute com sudo: sudo bash $0"; }

[[ -f "$RAIZ/udf.env" ]] || erro "Arquivo udf.env não encontrado em $RAIZ. Copie udf.env.exemplo para udf.env e preencha."
set -a
# shellcheck source=/dev/null
source "$RAIZ/udf.env"
set +a

for var in DOMINIO DOMINIO_EMAIL NOME_REPOSITORIO EMAIL_ADMIN NOME_ADMIN SOBRENOME_ADMIN \
           SENHA_ADMIN EMAIL_BIBLIOTECA EMAIL_ENCARREGADO DB_SENHA SMTP_HOST SMTP_PORTA EMAIL_REMETENTE \
           HANDLE_PREFIX DSPACE_VERSION SOLR_VERSION NODE_MAJOR JAVA_XMX SOLR_HEAP \
           BACKUP_DIR BACKUP_RETENCAO_DIAS USAR_CERTBOT; do
  valor="${!var:-}"
  [[ -n "$valor" ]] || erro "Variável $var vazia em udf.env"
  [[ "$valor" != *TROCAR* ]] || erro "Preencha a variável $var em udf.env"
done
for var in SMTP_USUARIO SMTP_SENHA; do   # podem ficar vazias se o SMTP não exigir login
  [[ "${!var:-}" != *TROCAR* ]] || erro "Preencha (ou deixe vazia) a variável $var em udf.env"
done
for var in DB_SENHA SENHA_ADMIN NOME_ADMIN SOBRENOME_ADMIN; do
  [[ "${!var}" != *"'"* ]] || erro "$var não pode conter aspas simples"
done

# render <modelo> <destino> [--properties]
# Substitui @@VARIAVEL@@ pelos valores do udf.env.
render() { python3 "$RAIZ/scripts/render.py" "$@"; }

como_dspace() { sudo -u dspace -H bash -lc "$*"; }
