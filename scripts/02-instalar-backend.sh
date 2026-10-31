#!/usr/bin/env bash
# Etapa 2: baixa, configura, compila e instala o backend do DSpace (API REST).
# Pode ser executado de novo para aplicar mudanças de configuração (faz "ant update").
source "$(dirname "$0")/lib.sh"
precisa_root

SRC="$BUILD_DIR/DSpace-dspace-${DSPACE_VERSION}"
CFG="$SRC/dspace/config"

log "Baixando código-fonte do DSpace ${DSPACE_VERSION}"
if [[ ! -d "$SRC" ]]; then
  como_dspace "cd '$BUILD_DIR' && wget -q -O dspace-${DSPACE_VERSION}.tar.gz \
    https://github.com/DSpace/DSpace/archive/refs/tags/dspace-${DSPACE_VERSION}.tar.gz \
    && tar xzf dspace-${DSPACE_VERSION}.tar.gz"
fi

log "Aplicando configurações da UDF"
for f in submission-forms.xml item-submission.xml default.license; do
  [[ -f "$CFG/$f.original" ]] || cp "$CFG/$f" "$CFG/$f.original"
  cp -f "$RAIZ/backend/$f" "$CFG/$f"
done
render "$RAIZ/backend/local.cfg" "$CFG/local.cfg" --properties
cp -f "$RAIZ/backend/registries/udf-metadados.xml" "$CFG/registries/udf-metadados.xml"
python3 "$RAIZ/scripts/aplicar-discovery.py" "$CFG/spring/api/discovery.xml"
chown -R dspace:dspace "$SRC"

log "Compilando (pode levar 10-20 minutos)"
como_dspace "cd '$SRC' && mvn -B -U package"

if [[ -x "$DSPACE_DIR/bin/dspace" ]]; then
  ALVO=update
  systemctl stop dspace 2>/dev/null || true
else
  ALVO=fresh_install
fi
log "Instalando em $DSPACE_DIR (ant $ALVO)"
como_dspace "cd '$SRC/dspace/target/dspace-installer' && ant $ALVO"

# "ant update" não sobrescreve configs existentes (gera *.new); copiamos as nossas por cima.
for f in local.cfg submission-forms.xml item-submission.xml default.license \
         registries/udf-metadados.xml spring/api/discovery.xml; do
  install -o dspace -g dspace -m 640 "$CFG/$f" "$DSPACE_DIR/config/$f"
done

log "Atualizando banco de dados e metadados personalizados"
como_dspace "$DSPACE_DIR/bin/dspace database migrate"
como_dspace "$DSPACE_DIR/bin/dspace registry-loader -metadata $DSPACE_DIR/config/registries/udf-metadados.xml"

log "Instalando núcleos do Solr"
cp -R "$DSPACE_DIR"/solr/* /var/solr/data/
chown -R solr:solr /var/solr/data
systemctl restart solr

log "Criando serviço systemd do backend"
render "$RAIZ/servidor/dspace.service" /etc/systemd/system/dspace.service
systemctl daemon-reload
systemctl enable dspace
systemctl restart dspace

log "Aguardando o backend subir (até 5 minutos)"
for _ in $(seq 1 60); do
  if curl -fs http://localhost:8080/server/api >/dev/null; then break; fi
  sleep 5
done
curl -fs http://localhost:8080/server/api >/dev/null \
  || erro "Backend não respondeu. Veja: journalctl -u dspace -n 200 e $DSPACE_DIR/log/"

if [[ "$ALVO" == fresh_install ]]; then
  log "Criando administrador $EMAIL_ADMIN"
  como_dspace "$DSPACE_DIR/bin/dspace create-administrator -e '$EMAIL_ADMIN' \
    -f '$NOME_ADMIN' -l '$SOBRENOME_ADMIN' -c pt-BR -p '$SENHA_ADMIN'" \
    || aviso "Não foi possível criar o administrador (talvez já exista)."
fi

log "Etapa 2 concluída. Próximo: sudo bash scripts/03-instalar-frontend.sh"
