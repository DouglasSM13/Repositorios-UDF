# Frontend do DSpace com o tema da UDF aplicado (ambiente de teste).
# Contexto do build: raiz do projeto (para acessar frontend/tema).

FROM docker.io/node:22-alpine AS build
RUN apk --no-cache add python3 make g++ wget

ARG DSPACE_VERSION=10.1
WORKDIR /app
RUN wget -q -O /tmp/ui.tar.gz https://github.com/DSpace/dspace-angular/archive/refs/tags/dspace-${DSPACE_VERSION}.tar.gz \
 && tar xzf /tmp/ui.tar.gz --strip-components=1 \
 && rm /tmp/ui.tar.gz
RUN npm ci

# Correções de bugs do DSpace
COPY frontend/correcoes /correcoes
RUN sh /correcoes/aplicar-correcoes.sh /app

# Tema da UDF (mesma lógica de scripts/03-instalar-frontend.sh)
ARG NOME_REPOSITORIO="Repositório Institucional de TCCs da UDF"
ARG EMAIL_BIBLIOTECA="biblioteca@udf.edu.br"
ARG EMAIL_ENCARREGADO="encarregado@udf.edu.br"
COPY frontend/tema /tema
RUN set -e; T=src/themes/dspace; \
    subst() { sed -e "s|@@NOME_REPOSITORIO@@|${NOME_REPOSITORIO}|g" -e "s|@@EMAIL_BIBLIOTECA@@|${EMAIL_BIBLIOTECA}|g" \
                  -e "s|@@EMAIL_ENCARREGADO@@|${EMAIL_ENCARREGADO}|g" "$1"; }; \
    cat /tema/cores.scss >> $T/styles/_theme_sass_variable_overrides.scss; \
    cat /tema/variaveis-css.scss >> $T/styles/_theme_css_variable_overrides.scss; \
    subst /tema/home-news.component.html | sed 's/@/\&#64;/g' > $T/app/home-page/home-news/home-news.component.html; \
    subst /tema/politica-privacidade.component.html | sed 's/@/\&#64;/g' \
        > src/app/info/privacy/privacy-content/privacy-content.component.html; \
    if [ -f /tema/logo.svg ]; then cp /tema/logo.svg src/assets/images/dspace-logo.svg; fi; \
    if [ -f /tema/favicon.ico ]; then cp /tema/favicon.ico src/assets/images/favicon.ico; fi; \
    cp -r /tema/i18n i18n-udf; \
    npm run merge-i18n -- -s i18n-udf

ENV NODE_OPTIONS="--max_old_space_size=4096"
RUN npm run build:prod

FROM docker.io/node:22-alpine
RUN npm install --global pm2
COPY --chown=node:node --from=build /app/dist /app/dist
COPY --chown=node:node --from=build /app/config /app/config
COPY --chown=node:node docker/frontend/dspace-ui.json /app/dspace-ui.json
WORKDIR /app
USER node
ENV NODE_ENV=production
EXPOSE 4000
ENTRYPOINT ["pm2-runtime", "start", "dspace-ui.json"]
CMD ["--json"]
