#!/usr/bin/env bash
# Backup diário do DSpace: banco, configurações e arquivos (PDFs).
# IMPORTANTE: copie @@BACKUP_DIR@@ para outro servidor/storage; backup no mesmo disco não protege contra falha do disco.
set -euo pipefail

DESTINO="@@BACKUP_DIR@@"
HOJE="$(date +%F)"
mkdir -p "$DESTINO/$HOJE"

# Banco de dados (formato custom: restaurar com pg_restore)
sudo -u postgres pg_dump -Fc dspace > "$DESTINO/$HOJE/dspace-db.dump"

# Configurações
tar czf "$DESTINO/$HOJE/config.tar.gz" -C /dspace config

# Arquivos (cópia espelhada; só transfere o que mudou)
rsync -a --delete /dspace/assetstore/ "$DESTINO/assetstore/"

# Remove backups diários antigos
find "$DESTINO" -mindepth 1 -maxdepth 1 -type d -name '20*' -mtime +@@BACKUP_RETENCAO_DIAS@@ -exec rm -rf {} +

echo "Backup concluído em $DESTINO/$HOJE"
