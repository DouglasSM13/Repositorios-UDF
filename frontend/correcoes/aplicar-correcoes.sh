#!/bin/sh
# Correções de bugs do dspace-angular aplicadas antes da compilação.
# Uso: sh aplicar-correcoes.sh <pasta-do-codigo-fonte-dspace-angular>
set -e
cd "$1"

# 1) Contrato de Usuário Final: a caixa "Li e concordo" era desmarcada sozinha
#    quando o store do usuário reemitia, deixando o botão "Salvar" desabilitado.
#    Correção: ler o estado inicial uma única vez (take(1)). Ref.: dspace-angular PR #5099.
ARQ=src/app/info/end-user-agreement/end-user-agreement.component.ts
if ! grep -q 'hasCurrentUserOrCookieAcceptedAgreement(false).pipe(take(1))' "$ARQ"; then
  sed -i 's/hasCurrentUserOrCookieAcceptedAgreement(false)\.subscribe(/hasCurrentUserOrCookieAcceptedAgreement(false).pipe(take(1)).subscribe(/' "$ARQ"
  grep -q 'hasCurrentUserOrCookieAcceptedAgreement(false).pipe(take(1))' "$ARQ" \
    || { echo "ERRO: correção do Contrato de Usuário não aplicada em $ARQ" >&2; exit 1; }
fi
echo "Correções aplicadas."
