#!/usr/bin/env bash
# Etapa 5: cria escolas/cursos, agenda tarefas e backup, e gera índices iniciais.
source "$(dirname "$0")/lib.sh"
precisa_root

MARCA_ESTRUTURA="$DSPACE_DIR/.estrutura-udf-importada"
if [[ ! -f "$MARCA_ESTRUTURA" ]]; then
  log "Criando comunidades (escolas) e coleções (cursos)"
  install -o dspace -g dspace -m 644 "$RAIZ/backend/estrutura-comunidades.xml" "$DSPACE_DIR/estrutura-comunidades.xml"
  como_dspace "$DSPACE_DIR/bin/dspace structure-builder -f $DSPACE_DIR/estrutura-comunidades.xml \
    -o $DSPACE_DIR/estrutura-resultado.xml -e '$EMAIL_ADMIN'"
  touch "$MARCA_ESTRUTURA"
  echo "Handles criados: veja $DSPACE_DIR/estrutura-resultado.xml"
else
  aviso "Estrutura já importada antes ($MARCA_ESTRUTURA). Para novos cursos, use a interface web."
fi

log "Instalando backup e tarefas agendadas"
render "$RAIZ/servidor/backup-dspace.sh" /usr/local/bin/backup-dspace.sh
chmod 750 /usr/local/bin/backup-dspace.sh
mkdir -p "$BACKUP_DIR"
install -m 644 "$RAIZ/servidor/cron-dspace" /etc/cron.d/dspace

log "Gravando os Termos de Uso"
TERMOS="$(mktemp --suffix=.html)"
render "$RAIZ/backend/termos-de-uso.html" "$TERMOS"
python3 "$RAIZ/scripts/aplicar-termos.py" "$TERMOS" --api "https://$DOMINIO/server" \
  --email "$EMAIL_ADMIN" --senha "$SENHA_ADMIN" \
  || aviso "Termos de Uso não gravados; rode de novo esta etapa após conferir o HTTPS."
rm -f "$TERMOS"

log "Gerando índices iniciais"
como_dspace "$DSPACE_DIR/bin/dspace index-discovery -b"
como_dspace "$DSPACE_DIR/bin/dspace oai import -c" || aviso "oai import falhou; veja $DSPACE_DIR/log/"
como_dspace "$DSPACE_DIR/bin/dspace generate-sitemaps" || true

log "Instalação concluída!"
cat <<EOF

  Repositório: https://$DOMINIO
  Login admin: $EMAIL_ADMIN
  OAI-PMH:     https://$DOMINIO/server/oai/request?verb=Identify

  Falta fazer pela interface web (ver README.md, seção "Depois da instalação"):
   - definir em cada coleção quem deposita e quem revisa (Editar coleção > Funções)
   - testar uma submissão completa
EOF
