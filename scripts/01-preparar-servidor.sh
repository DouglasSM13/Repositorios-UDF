#!/usr/bin/env bash
# Etapa 1: pacotes do sistema, usuário dspace, PostgreSQL, Solr e firewall.
source "$(dirname "$0")/lib.sh"
precisa_root

log "Instalando pacotes do sistema"
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get -y upgrade
DEBIAN_FRONTEND=noninteractive apt-get install -y \
  openjdk-21-jdk maven ant git curl wget unzip rsync python3 lsof \
  postgresql postgresql-contrib nginx certbot python3-certbot-nginx ufw

log "Criando usuário e diretórios"
id dspace &>/dev/null || useradd -m -s /bin/bash dspace
mkdir -p "$DSPACE_DIR" "$UI_DIR" "$BUILD_DIR" "$BACKUP_DIR"
chown dspace:dspace "$DSPACE_DIR" "$UI_DIR" "$BUILD_DIR"

log "Configurando PostgreSQL"
systemctl enable --now postgresql
if ! sudo -u postgres psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='dspace'" | grep -q 1; then
  sudo -u postgres psql -c "CREATE USER dspace WITH PASSWORD '${DB_SENHA}';"
else
  sudo -u postgres psql -c "ALTER USER dspace WITH PASSWORD '${DB_SENHA}';"
fi
if ! sudo -u postgres psql -tAc "SELECT 1 FROM pg_database WHERE datname='dspace'" | grep -q 1; then
  sudo -u postgres createdb --owner=dspace --encoding=UNICODE dspace
fi

log "Instalando Solr ${SOLR_VERSION}"
if [[ ! -d "/opt/solr-${SOLR_VERSION}" ]]; then
  cd /tmp
  wget -q "https://archive.apache.org/dist/solr/solr/${SOLR_VERSION}/solr-${SOLR_VERSION}.tgz"
  tar xzf "solr-${SOLR_VERSION}.tgz" "solr-${SOLR_VERSION}/bin/install_solr_service.sh" --strip-components=2
  bash ./install_solr_service.sh "solr-${SOLR_VERSION}.tgz" -n
fi

# Solr 9.8+ precisa liberar <lib> nos configsets do DSpace; Solr só escuta localmente.
if ! grep -q 'UDF-DSPACE' /etc/default/solr.in.sh; then
  cat >> /etc/default/solr.in.sh <<EOF

# UDF-DSPACE
SOLR_OPTS="\$SOLR_OPTS -Dsolr.config.lib.enabled=true"
SOLR_HEAP="${SOLR_HEAP}"
SOLR_JETTY_HOST="127.0.0.1"
EOF
fi
systemctl enable solr
systemctl restart solr

log "Configurando firewall (SSH, HTTP e HTTPS)"
ufw allow OpenSSH
ufw allow 'Nginx Full'
ufw --force enable

log "Etapa 1 concluída. Próximo: sudo bash scripts/02-instalar-backend.sh"
