# Repositório de TCCs da UDF (DSpace 10)

Configuração e scripts de instalação de um repositório de TCCs nos moldes do
[BDM/UnB](https://bdm.unb.br/), usando DSpace 10.1 em Ubuntu Server 24.04.

## O que tem aqui

```
udf.env.exemplo                  <- VARIÁVEIS: copie para udf.env e preencha antes de tudo
scripts/
  instalar-tudo.sh               roda as 5 etapas em sequência
  01-preparar-servidor.sh        pacotes, Java 21, PostgreSQL, Solr 9, firewall
  02-instalar-backend.sh         compila e instala o DSpace (API REST) + serviço systemd
  03-instalar-frontend.sh        Node 22, visual da UDF, compila e publica a interface
  04-configurar-nginx.sh         proxy reverso + HTTPS (Let's Encrypt)
  05-pos-instalacao.sh           cria escolas/cursos, backup, tarefas agendadas
  lib.sh, render.py, aplicar-discovery.py   (auxiliares)
backend/
  local.cfg                      configuração principal do DSpace
  submission-forms.xml           campos do formulário de depósito do TCC
  item-submission.xml            etapas do depósito
  default.license                termo de autorização (MODELO: validar com o jurídico)
  termos-de-uso.html             Termos de Uso, aceitos no 1º login (MODELO: validar com o jurídico)
  estrutura-comunidades.xml      escolas e cursos (EXEMPLO: confirmar com a UDF)
  registries/udf-metadados.xml   campos extras: curso, coorientador, banca, área CNPq
frontend/
  config.prod.yml, dspace-ui.json
  tema/                          cores, texto da página inicial, traduções, logo
servidor/
  dspace.service, nginx-repositorio.conf, backup-dspace.sh, cron-dspace
```

## O que foi configurado

| Recurso | Como ficou |
|---|---|
| Estrutura | Comunidades = escolas, Coleções = cursos (como o BDM) |
| Formulário de depósito | Título, título em inglês, autor(es), orientador, coorientador, banca, data de defesa, curso, tipo, idioma, resumo/abstract, palavras-chave, área CNPq, licença CC |
| Etapas do depósito | Curso → Identificação → Resumo e assuntos → PDF → Acesso/embargo → Termo de autorização |
| Navegação | Por data, autor, título, assunto, **orientador** e **curso** |
| Busca (filtros laterais) | Filtros padrão + **Orientador** e **Curso** |
| Cadastro | Só e-mails institucionais (`@udf.edu.br`) |
| Idioma | Português como padrão, inglês opcional |
| Visibilidade | OAI-PMH ativo (Oasisbr/IBICT), meta tags do Google Acadêmico, sitemaps |
| Manutenção | Extração de texto dos PDFs, OAI, sitemaps, limpeza e backup diários |

## Antes de instalar: checklist

1. **Servidor:** Ubuntu Server 24.04, 4 vCPUs, 8–16 GB de RAM, disco ≥ 50 GB + acervo × 2.
2. **DNS:** o domínio (ex.: `repositorio.udf.edu.br`) apontando para o IP do servidor, com as portas 80 e 443 abertas.
3. **Preencher `udf.env`:** copie `udf.env.exemplo` para `udf.env` e preencha todos os campos `TROCAR` (admin, senhas, SMTP). O `udf.env` fica fora do Git (tem senhas).
4. **Confirmar com a UDF:**
   - Escolas e cursos em `backend/estrutura-comunidades.xml` **e** a lista `cursos` em `backend/submission-forms.xml` (as duas precisam ser iguais).
   - Os textos jurídicos (biblioteca + jurídico + Encarregado de Dados):
     termo de autorização (`backend/default.license`), Termos de Uso (`backend/termos-de-uso.html`)
     e Política de Privacidade (`frontend/tema/politica-privacidade.component.html`).
   - As cores oficiais em `frontend/tema/cores.scss` e `frontend/tema/variaveis-css.scss`.
5. **Logo (opcional):** salve como `frontend/tema/logo.svg` (e `favicon.ico`, se quiser).
6. **Handle:** se a UDF registrar um prefixo em handle.net, coloque-o em `HANDLE_PREFIX` **antes** de importar o acervo.

## Instalação

Do seu computador, copie esta pasta para o servidor:

```bash
scp -r "REPOSITORIO UDF" usuario@servidor:~/repositorio-udf
```

No servidor:

```bash
cd ~/repositorio-udf
sudo bash scripts/instalar-tudo.sh
```

Ou rode uma etapa por vez (`sudo bash scripts/01-preparar-servidor.sh`, depois a 02 e assim por diante). A instalação completa leva de 40 a 60 minutos, a maior parte na compilação.

### Para mudar algo depois

| Mudou… | Rode de novo |
|---|---|
| `local.cfg`, formulários, termo, metadados | `sudo bash scripts/02-instalar-backend.sh` |
| Cores, logo, página inicial, traduções, Política de Privacidade | `sudo bash scripts/03-instalar-frontend.sh` |
| Termos de Uso | `sudo bash scripts/05-pos-instalacao.sh` (ou edite pela interface: Administração → Editar site) |
| Domínio / HTTPS | `sudo bash scripts/04-configurar-nginx.sh` |

Mudanças só nos formulários também podem ser feitas direto em `/dspace/config/` seguidas de `sudo systemctl restart dspace`.

## Depois da instalação (pela interface web)

1. Entre em `https://SEU-DOMINIO` com o e-mail e a senha de admin do `udf.env`.
2. Em cada coleção (curso): **Editar coleção → Funções (Roles)**:
   - **Submitters:** quem deposita (grupo de alunos ou secretaria do curso);
   - **Editors / Reviewers:** bibliotecários que revisam e aprovam.
3. Faça um depósito de teste completo e aprove-o pelo fluxo de revisão.
4. Confira o OAI em `https://SEU-DOMINIO/server/oai/request?verb=Identify` e peça a inclusão no **Oasisbr (IBICT)**.
5. Cadastre o repositório no OpenDOAR e no Google Search Console (enviando o sitemap).

## Problemas comuns

| Sintoma | Onde olhar |
|---|---|
| Backend não sobe | `journalctl -u dspace -n 200` e `/dspace/log/dspace.log` |
| Página em branco / erro 502 | `sudo -u dspace pm2 logs dspace-ui` |
| Busca vazia | `sudo -u dspace /dspace/bin/dspace index-discovery -b` |
| Solr com erro de `<lib>` | conferir `-Dsolr.config.lib.enabled=true` em `/etc/default/solr.in.sh` |
| Login não funciona | o site precisa estar em **HTTPS** |
| Rótulo aparecendo como `search.filters.filter.advisor.head` | rode a etapa 03 de novo (traduções) |

## Backup

O backup roda todo dia às 3h30 e grava em `BACKUP_DIR`: dump do banco, configurações e cópia espelhada dos PDFs.
**Copie essa pasta para outro servidor ou storage** (backup no mesmo disco não protege contra falha de disco).
Para restaurar o banco: `pg_restore -U dspace -d dspace --clean dspace-db.dump`.

## Observações

- Estes arquivos foram validados contra o código do DSpace 10.1 (sintaxe XML, nomes das etapas, caminhos do tema), mas **ainda não foram executados num servidor real**. Faça a primeira instalação num servidor de teste.
- Os arquivos originais do DSpace que foram substituídos ficam salvos com a extensão `.original` em `/home/dspace/build/`.
- O formulário substitui o padrão do DSpace; os formulários de "Entidades" (Pessoa, Projeto etc.) não são usados neste repositório.
