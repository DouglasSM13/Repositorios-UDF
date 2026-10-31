#!/usr/bin/env bash
# Executa todas as etapas em sequência. Uso: sudo bash scripts/instalar-tudo.sh
set -euo pipefail
DIR="$(dirname "$0")"
for etapa in 01-preparar-servidor 02-instalar-backend 03-instalar-frontend 04-configurar-nginx 05-pos-instalacao; do
  bash "$DIR/$etapa.sh"
done
