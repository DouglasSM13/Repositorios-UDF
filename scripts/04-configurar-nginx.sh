#!/usr/bin/env bash
# Etapa 4: Nginx como proxy reverso e certificado HTTPS.
source "$(dirname "$0")/lib.sh"
precisa_root

log "Configurando Nginx para $DOMINIO"
render "$RAIZ/servidor/nginx-repositorio.conf" /etc/nginx/sites-available/repositorio
ln -sf /etc/nginx/sites-available/repositorio /etc/nginx/sites-enabled/repositorio
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl enable nginx
systemctl reload nginx

if [[ "$USAR_CERTBOT" == "sim" ]]; then
  log "Obtendo certificado HTTPS (Let's Encrypt)"
  certbot --nginx -d "$DOMINIO" -m "$EMAIL_ADMIN" --agree-tos --redirect -n \
    || erro "Certbot falhou. Confira se o DNS de $DOMINIO aponta para este servidor e a porta 80 está liberada."
else
  aviso "USAR_CERTBOT=nao: instale o certificado institucional em /etc/nginx/sites-available/repositorio
  (listen 443 ssl; ssl_certificate ...; ssl_certificate_key ...;) e redirecione a porta 80 para 443.
  Sem HTTPS o login do DSpace NÃO funciona."
fi

log "Etapa 4 concluída. Teste https://$DOMINIO no navegador."
log "Próximo: sudo bash scripts/05-pos-instalacao.sh"
