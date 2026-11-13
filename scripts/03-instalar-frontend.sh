#!/usr/bin/env bash
# Etapa 3: instala Node.js, aplica o visual da UDF e compila/publica o frontend (Angular).
# Pode ser executado de novo após mudar cores, textos ou logo.
source "$(dirname "$0")/lib.sh"
precisa_root

log "Instalando Node.js ${NODE_MAJOR} e PM2"
if ! command -v node >/dev/null || [[ "$(node -v | cut -d. -f1)" != "v${NODE_MAJOR}" ]]; then
  curl -fsSL "https://deb.nodesource.com/setup_${NODE_MAJOR}.x" | bash -
  DEBIAN_FRONTEND=noninteractive apt-get install -y nodejs
fi
command -v pm2 >/dev/null || npm install -g pm2

SRC="$BUILD_DIR/dspace-angular-dspace-${DSPACE_VERSION}"
TEMA="$SRC/src/themes/dspace"
NOSSO_TEMA="$RAIZ/frontend/tema"

log "Baixando código-fonte do frontend ${DSPACE_VERSION}"
if [[ ! -d "$SRC" ]]; then
  como_dspace "cd '$BUILD_DIR' && wget -q -O dspace-angular-${DSPACE_VERSION}.tar.gz \
    https://github.com/DSpace/dspace-angular/archive/refs/tags/dspace-${DSPACE_VERSION}.tar.gz \
    && tar xzf dspace-angular-${DSPACE_VERSION}.tar.gz"
fi

log "Aplicando correções de bugs do DSpace"
sh "$RAIZ/frontend/correcoes/aplicar-correcoes.sh" "$SRC"

log "Aplicando identidade visual da UDF"
# Cores (variáveis SCSS e CSS do tema padrão "dspace")
for par in "_theme_sass_variable_overrides.scss:cores.scss" "_theme_css_variable_overrides.scss:variaveis-css.scss"; do
  alvo="$TEMA/styles/${par%%:*}"; origem="$NOSSO_TEMA/${par##*:}"
  if [[ -f "$alvo" ]]; then
    [[ -f "$alvo.original" ]] || cp "$alvo" "$alvo.original"
    cat "$alvo.original" "$origem" > "$alvo"
  else
    aviso "Arquivo $alvo não existe nesta versão; cores não aplicadas."
  fi
done

# Texto da página inicial
NEWS="$TEMA/app/home-page/home-news/home-news.component.html"
if [[ -f "$NEWS" ]]; then
  [[ -f "$NEWS.original" ]] || cp "$NEWS" "$NEWS.original"
  render "$NOSSO_TEMA/home-news.component.html" "$NEWS"
  # Angular 17+ reserva @ para control flow; e-mails devem ser entidades HTML.
  sed -i 's/@/\&#64;/g' "$NEWS"
else
  aviso "Arquivo $NEWS não existe nesta versão; página inicial não personalizada."
fi

# Política de Privacidade (template Angular: a arroba dos e-mails precisa virar &#64;)
PRIV="$SRC/src/app/info/privacy/privacy-content/privacy-content.component.html"
[[ -f "$PRIV.original" ]] || cp "$PRIV" "$PRIV.original"
render "$NOSSO_TEMA/politica-privacidade.component.html" "$PRIV"
sed -i 's/@/\&#64;/g' "$PRIV"

# Logo (opcional): coloque frontend/tema/logo.svg
if [[ -f "$NOSSO_TEMA/logo.svg" ]]; then
  cp -f "$NOSSO_TEMA/logo.svg" "$SRC/src/assets/images/dspace-logo.svg"
else
  aviso "frontend/tema/logo.svg não encontrado; mantendo o logo padrão."
fi
[[ -f "$NOSSO_TEMA/favicon.ico" ]] && cp -f "$NOSSO_TEMA/favicon.ico" "$SRC/src/assets/images/favicon.ico"
# Traduções ficam dentro do código-fonte para o usuário dspace conseguir lê-las
rm -rf "$SRC/i18n-udf" && cp -r "$NOSSO_TEMA/i18n" "$SRC/i18n-udf"
chown -R dspace:dspace "$SRC"

log "Instalando dependências (npm)"
como_dspace "cd '$SRC' && (npm ci || npm install)"

log "Aplicando traduções da UDF"
como_dspace "cd '$SRC' && npm run merge-i18n -- -s i18n-udf" \
  || aviso "merge-i18n falhou; rótulos de Orientador/Curso podem aparecer como chaves."

log "Compilando frontend (pode levar 10-20 minutos)"
como_dspace "cd '$SRC' && NODE_OPTIONS=--max-old-space-size=4096 npm run build:prod"

log "Publicando em $UI_DIR"
rm -rf "$UI_DIR/dist"
cp -r "$SRC/dist" "$UI_DIR/dist"
mkdir -p "$UI_DIR/config"
render "$RAIZ/frontend/config.prod.yml" "$UI_DIR/config/config.prod.yml"
cp -f "$RAIZ/frontend/dspace-ui.json" "$UI_DIR/dspace-ui.json"
chown -R dspace:dspace "$UI_DIR"

log "Iniciando frontend com PM2"
como_dspace "pm2 startOrReload '$UI_DIR/dspace-ui.json' && pm2 save"
pm2 startup systemd -u dspace --hp /home/dspace >/dev/null

log "Etapa 3 concluída. Próximo: sudo bash scripts/04-configurar-nginx.sh"
