#!/usr/bin/env bash
# Etapa 3: importa no DSpace os pacotes gerados pela etapa 2. Rodar NO SERVIDOR.
# Uso: sudo bash migracao/etapa3_importar.sh <pasta-dos-pacotes> <email-do-admin>
set -euo pipefail

[[ $EUID -eq 0 ]] || { echo "Execute com sudo." >&2; exit 1; }
[[ $# -eq 2 ]] || { echo "Uso: sudo bash $0 <pasta-dos-pacotes> <email-do-admin>" >&2; exit 1; }
ORIGEM="$(realpath "$1")"
EMAIL="$2"
[[ -d "$ORIGEM" ]] || { echo "Pasta não encontrada: $ORIGEM" >&2; exit 1; }

LOTE="/dspace/imports/lote-$(date +%Y%m%d-%H%M%S)"
mkdir -p /dspace/imports
cp -r "$ORIGEM" "$LOTE"
chown -R dspace:dspace /dspace/imports

echo "==> Importando $(ls "$LOTE" | wc -l) itens"
sudo -u dspace /dspace/bin/dspace import --add --eperson="$EMAIL" --source="$LOTE" --mapfile="$LOTE.map"

echo "==> Extraindo texto dos PDFs para a busca"
sudo -u dspace /dspace/bin/dspace filter-media

cat <<EOF

Importação concluída. Itens criados listados em: $LOTE.map
Para DESFAZER este lote:
  sudo -u dspace /dspace/bin/dspace import --delete --mapfile=$LOTE.map
EOF
