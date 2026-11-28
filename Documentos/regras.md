# Repositório de TCCs da UDF: regras de negócio e descrição do sistema

**Legenda:** 

- ✅ Vigente (configurado e testado no ambiente Docker)  
- ⏳ Pendente  
- ⚠️ Atenção

---

## 1. Visão geral

### 1.1 Objetivo
  Reunir, preservar e dar acesso aberto aos Trabalhos de Conclusão de Curso (TCCs) produzidos pelos
estudantes do Centro Universitário do Distrito Federal (UDF), nos moldes da
[Biblioteca Digital da Produção Intelectual Discente da UnB (BDM)](https://bdm.unb.br/).

### 1.2 Escopo
| Dentro do escopo | Fora do escopo (por enquanto) |
|---|---|
| TCCs de graduação, TCCs em formato de artigo, monografias de especialização | Dissertações, teses, artigos de docentes |
| Depósito on-line pelo site | Integração com o sistema acadêmico |
| Migração do acervo legado (PDFs soltos) | Registro de banca e nota no sistema (ver P-14) |
| Divulgação em agregadores (Oasisbr, Google Acadêmico) | Login institucional único (ver P-10) |

### 1.3 Tecnologia
| Componente | Versão | Função |
|---|---|---|
| DSpace (backend) | 10.1 | API REST, regras de negócio, OAI-PMH |
| DSpace Angular (frontend) | 10.1 | Interface pública e administrativa |
| PostgreSQL | 16 | Banco de dados |
| Apache Solr | 9.10 | Busca e estatísticas |
| Java / Node.js | 21 / 22 | Ambientes de execução |
| Nginx + HTTPS | — | Endereço público e certificado |
| Ubuntu Server | 24.04 LTS | Sistema operacional (produção) |

### 1.4 Ambientes
| Ambiente | Situação | Endereço |
|---|---|---|
| Teste (Docker, máquina local) | ✅ No ar | Interface `http://localhost:4000` · API `http://localhost:8080/server` |
| Produção (servidor da UDF) | ⏳ Aguardando Servidor | `https://repositorio-udf.udf.edu.br` (sugerido) |

---

## 2. Perfis de usuário

| Perfil | Quem é | O que pode fazer | Situação |
|---|---|---|---|
| Visitante | Qualquer pessoa, sem login | Buscar, navegar, ler metadados, baixar PDFs em acesso aberto | ✅ |
| Usuário cadastrado | Pessoa com conta (e-mail `@udf.edu.br`) | O mesmo do visitante + assinar avisos de novos TCCs | ✅ |
| Depositante (*Submitter*) | Aluno ou secretaria do curso, por coleção | Depositar TCC na coleção do seu curso | ⏳ Grupos não definidos (P-09) |
| Revisor (*Reviewer/Editor*) | Bibliotecário(a) | Revisar, corrigir metadados, aprovar ou rejeitar depósitos | ⏳ Grupos não definidos (P-09) |
| Administrador | Equipe da biblioteca / TI | Tudo, inclusive estrutura, usuários, Termos de Uso e importação em lote | ✅ |

---

## 3. Estrutura do acervo

### RN-01 ✅ Organização hierárquica
- **Comunidade = Escola** (agrupamento de cursos).
- **Coleção = Curso de graduação**.
- **Item = um TCC**, com seus metadados e o PDF.

### RN-02 ✅ Lista oficial de áreas e cursos
A estrutura (7 áreas, 47 cursos) segue a lista oficial enviada pela UDF (P-04). Arquivos: `backend/estrutura-comunidades.xml` e a lista `cursos` em
`backend/submission-forms.xml`. **As duas listas devem ser idênticas**: o curso informado no
formulário e o nome da coleção são comparados pelo nome.

| Área (Comunidade) | Cursos (Coleções) |
|---|---|
| Saúde | Biomedicina, Educação Física, Enfermagem, Farmácia, Fisioterapia, Fonoaudiologia, Medicina Veterinária, Naturologia, Nutrição, Odontologia, Óptica e Optometria, Psicologia, Terapia Ocupacional |
| Arquitetura, Design, Artes e Moda | Arquitetura e Urbanismo |
| Comunicação | Jornalismo, Publicidade e Propaganda, Relações Públicas |
| Direito, Relações Internacionais e Ciência Política | Direito, Relações Internacionais, Ciência Política |
| Educação | Ciências Biológicas, Filosofia, Geografia, História, Matemática, Psicopedagogia, Química, Física, Teologia, Interdisciplinar em Humanidades, Estudos Teóricos Psicanalíticos e Sociais |
| Engenharia e Tecnologia | Ciência da Computação, Engenharia Ambiental, Engenharia Civil, Engenharia de Computação, Engenharia de Produção, Engenharia de Software, Engenharia Elétrica, Engenharia Mecânica, Engenharia Mecatrônica, Sistemas de Informação, Agronomia |
| Gestão e Negócios | Administração, Administração Pública, Ciências Contábeis, Ciências Econômicas, Serviço Social |

### RN-03 ✅ Novos cursos
Depois da carga inicial, novas escolas e cursos são criados pela interface (Administração → Novo →
Comunidade/Coleção). O curso também deve ser incluído na lista `cursos` do formulário.

---

## 4. Cadastro, acesso e conta

### RN-04 ✅ Cadastro restrito ao domínio institucional
Somente e-mails `@udf.edu.br` podem criar conta sozinhos (`authentication-password.domain.valid`).
Outras contas só podem ser criadas por um administrador.

### RN-05 ✅ Aceite obrigatório dos Termos de Uso
No primeiro login, o usuário é levado à página **Termos de Uso** e só navega logado depois de marcar
"Li e concordo com os Termos de Uso e a Política de Privacidade". O aceite fica registrado na conta.

### RN-06 ✅ Idioma
- Interface em **português do Brasil** por padrão; inglês disponível no seletor.
- ⚠️ Regra técnica: o idioma gravado na conta deve usar **hífen** (`pt-BR`), nunca sublinhado
  (`pt_BR`). Com sublinhado, o navegador bloqueia todas as chamadas do usuário logado (problema já
  ocorrido e corrigido; o script de instalação cria o admin com `pt-BR`).

### RN-07 ✅ HTTPS obrigatório em produção
Sem HTTPS o login não funciona. O script de instalação emite certificado Let's Encrypt ou usa o
certificado institucional.

---

## 5. Depósito de TCC

### RN-08 ✅ Processo único de depósito
Todas as coleções usam o mesmo processo (`tcc`), com as etapas:

1. **Coleção**: escolha do curso.
2. **Identificação**: dados do trabalho e das pessoas.
3. **Resumo e assuntos**.
4. **Envio do PDF**.
5. **Condições de acesso**: aberto ou embargo.
6. **Termo de autorização**: aceite obrigatório.

### RN-09 ✅ Campos do formulário

| Campo | Metadado | Obrig. | Regra de preenchimento |
|---|---|:-:|---|
| Título | `dc.title` | ✅ | Como na folha de rosto; subtítulo após dois-pontos |
| Título em outro idioma | `dc.title.alternative` | | Geralmente em inglês |
| Autor(es) | `dc.contributor.author` | ✅ | **Sobrenome, Nome**; repetível (trabalhos em grupo) |
| Orientador(a) | `dc.contributor.advisor` | ✅ | Sobrenome, Nome; um valor |
| Coorientador(a) | `dc.contributor.coadvisor` | | Sobrenome, Nome |
| Banca examinadora | `dc.contributor.referee` | | Sobrenome, Nome; repetível; sem repetir o orientador |
| Data de defesa | `dc.date.issued` | ✅ | AAAA, AAAA-MM ou AAAA-MM-DD |
| Curso | `dc.publisher.course` | ✅ | Lista controlada; deve ser o mesmo da coleção |
| Tipo de documento | `dc.type` | ✅ | Lista controlada |
| Idioma | `dc.language.iso` | ✅ | Lista controlada (código ISO 639-2: `por`, `eng`, `spa`) |
| Resumo / Abstract | `dc.description.abstract` | ✅ | Repetível, com idioma de cada valor (pt_BR, en, es) |
| Palavras-chave | `dc.subject` | ✅ | Uma por vez; 3 a 5, como no trabalho |
| Área do conhecimento | `dc.subject.cnpq` | | Grande área CNPq |
| Licença de uso | `dc.rights` | ✅ | Lista controlada |
| Observações | `dc.description` | | Livre |
| Arquivo (PDF) | — | ✅ | Pelo menos um arquivo; até 512 MB |

Campos criados especificamente para a UDF (registro `backend/registries/udf-metadados.xml`):
`dc.publisher.course`, `dc.contributor.coadvisor`, `dc.contributor.referee`, `dc.subject.cnpq`.

### RN-10 ✅ Listas controladas
| Lista | Valores |
|---|---|
| Tipo | TCC (Graduação) · Artigo (TCC em formato de artigo) · Monografia de Especialização |
| Idioma | Português · Inglês · Espanhol · Outro |
| Área CNPq | as 9 grandes áreas (Exatas e da Terra, Biológicas, Engenharias, Saúde, Agrárias, Sociais Aplicadas, Humanas, Linguística/Letras/Artes, Multidisciplinar) |
| Licença | CC BY 4.0 · CC BY-NC 4.0 · CC BY-NC-ND 4.0 (sugerida na dúvida) · Todos os direitos reservados |
| Curso | ver RN-02 |

### RN-11 ✅ Condições de acesso ao arquivo
O depositante escolhe uma opção:

- **Acesso aberto**: o PDF fica disponível para qualquer pessoa.
- **Embargo**: o PDF fica restrito até a data informada. Os metadados continuam visíveis.
- **Lease**: acesso até uma data.
- **Restrito a administradores**.

### RN-12 ✅ Termo de autorização
Aceite obrigatório na última etapa (texto em `backend/default.license`). Pelo termo, o autor:
- Autoriza a publicação não exclusiva e gratuita;
- Declara a originalidade do trabalho e o respeito a direitos de terceiros e à LGPD;
- Mantém os direitos autorais.

⚠️ O texto é um **modelo** (P-06).

### RN-13 ⏳ Fluxo de aprovação
- **Hoje:** nenhuma coleção tem revisores, então o depósito é **publicado imediatamente**.
- **Previsto:** com revisores definidos por coleção, o depósito fica "aguardando revisão". A
  biblioteca assume a tarefa e **aprova** (publica) ou **rejeita** (com motivo, devolvendo ao
  depositante). Depende de P-09.

---

## 6. Descoberta e visibilidade

### RN-14 ✅ Navegação
Por **data de publicação, autor, título, assunto, orientador e curso**, no site todo e dentro de
cada escola/curso.

### RN-15 ✅ Busca
- Retorna **somente TCCs**; escolas e cursos não aparecem misturados nos resultados.
- Filtros laterais: **Autor, Orientador (inclui coorientador), Curso**, Assunto, Data, Tem arquivos,
  Tipo de acesso.
- Busca no **texto completo dos PDFs** após a extração noturna (RN-24).

### RN-16 ✅ Página da escola
Ao abrir uma escola, a primeira aba é **"Subcomunidades e Coleções"** (lista de cursos), como no BDM.
A busca fica na última aba.

### RN-17 ✅ Página inicial
Título do repositório, texto de apresentação, contato da biblioteca e lista de escolas.

### RN-18 ✅ Interoperabilidade e divulgação
- **OAI-PMH** ativo em `/server/oai`, para coleta pelo Oasisbr/IBICT e outros agregadores.
- Meta tags do **Google Acadêmico** nas páginas dos itens.
- **Sitemaps** gerados diariamente.
- ⏳ O cadastro no Oasisbr, no OpenDOAR e no Google Search Console é feito após a publicação (P-17).

### RN-19 ✅ Identificador permanente
Cada item recebe um link permanente `…/handle/<prefixo>/<número>`. ⚠️ Hoje o prefixo é o de teste
(`123456789`); ver P-08.

---

## 7. Direitos autorais e privacidade

### RN-20 ✅ Termos de Uso
Texto em `backend/termos-de-uso.html`, gravado no DSpace (pode ser editado pela interface em
Administração → Editar site). Ele cobre:
- Cadastro;
- Responsabilidades de quem deposita;
- Uso do conteúdo conforme a licença;
- Pedido de retirada;
- Legislação aplicável (Leis 9.610/98, 12.965/14 e 13.709/18).

⚠️ É um modelo (P-06).  
⚠️ Limitação: o DSpace guarda **uma única versão**, então o texto em
português aparece também na interface em inglês.

### RN-21 ✅ Política de Privacidade (LGPD)
Texto em `frontend/tema/politica-privacidade.component.html`. Ela informa:
- O controlador (UDF);
- Os dados coletados e suas finalidades;
- As bases legais;
- **O que é público** (nomes, orientador, resumo);
- Os prazos de guarda (trabalhos: indeterminado; cadastro: enquanto ativo; registros de acesso:
  Mínimo de 6 meses);
- Os direitos do titular (art. 18);
- O contato do Encarregado.

⚠️ É um modelo (P-06, P-07).

### RN-22 ✅ Retirada de conteúdo
Pedidos de retirada por violação de direitos são enviados ao e-mail da biblioteca, que analisa o
caso e pode restringir o acesso ao arquivo durante a análise.

### RN-23 ✅ Dados não publicados
E-mail, telefone e dados de navegação dos usuários **não** são exibidos nem compartilhados.

---

## 8. Migração do acervo legado

Kit em `migracao/` (instruções em `migracao/README.md`). 

Fluxo:

```
PDFs ──▶ extração automática ──▶ planilha ──▶ revisão da biblioteca ──▶ pacotes ──▶ importação
```

### RN-24 ✅ Extração automática é apenas um apoio
O programa pré-preenche a planilha a partir de:
- folha de rosto;
- folha de aprovação;
- resumo e abstract;
- propriedades do PDF.

**Toda linha deve ser conferida com o PDF aberto.** A coluna "Extração automática" indica o que
faltou ou merece atenção:
- título convertido de maiúsculas;
- orientador diferente entre páginas;
- PDF sem texto (escaneado).

Testado com 2 TCCs reais da UDF (gerados pelo Google Docs): todos os campos principais foram extraídos.

### RN-25 ✅ Regras da planilha
- Somente linhas com **"Revisado?" = sim** são importadas.
- Nomes no formato **Sobrenome, Nome**. A matrícula ao lado do nome é removida automaticamente.
- Vários valores numa célula: separados por `||`.
- Curso, tipo, idioma, área, licença, autorização e acesso: somente valores das listas.
- Os cabeçalhos e os nomes dos arquivos PDF não podem ser alterados.

### RN-26 ✅ Direitos no acervo legado
- **Sem termo de autorização assinado → "Acesso ao PDF" = restrito** (regra validada pelo sistema:
  a combinação "sem autorização" + "aberto" é rejeitada).
- Item restrito: título, autor e resumo ficam públicos; o PDF fica visível só para administradores.
- Quando a autorização chegar, o acesso é liberado pela interface.
- Padrões da planilha: acesso **restrito**; licença **Todos os direitos reservados**.

### RN-27 ✅ Validação e importação
- Linhas com erro não geram pacote e aparecem no relatório (`…-relatorio.csv`). Exemplos de erro:
  campo obrigatório vazio, nome fora do formato, data inválida, curso sem coleção, PDF ausente ou
  repetido.
- Cada TCC é associado à coleção de **mesmo nome do curso** no DSpace.
- Itens importados são **publicados direto**, sem passar pelo fluxo de aprovação.
- Cada lote gera um arquivo `.map` que permite **desfazer o lote inteiro**.

### RN-28 ✅ Boas práticas de migração
1. Fazer um **lote piloto** (10 a 20 TCCs) antes do restante.
2. Importar **depois** de definir o prefixo Handle definitivo (P-08).
3. Dividir em lotes (por curso ou por ano), com uma planilha por lote.
4. Guardar a planilha revisada e o `.map` de cada lote.
5. PDFs escaneados: aplicar OCR (ex.: OCRmyPDF) antes da extração.

---

## 9. Operação e manutenção

### RN-29 ✅ Rotinas automáticas (produção, `/etc/cron.d/dspace`)
| Horário | Rotina |
|---|---|
| 01:00 diário | Extração de texto dos PDFs e miniaturas (`filter-media`) |
| 02:30 diário | Atualização do OAI-PMH |
| 03:00 diário | Sitemaps |
| 03:30 diário | **Backup** |
| 06:00 diário | E-mails de assinatura (novos TCCs nas coleções seguidas) |
| Domingo 04:00 | Limpeza de arquivos excluídos e otimização da busca |

### RN-30 ✅ Backup
- Diário: dump do banco, configurações e cópia espelhada dos PDFs.
- Retenção de **14 dias** (configurável em `udf.env`).
- ⚠️ **Obrigatório copiar para fora do servidor** (P-16): backup no mesmo disco não protege contra falha
  do disco.

### RN-31 ✅ Configuração centralizada
Todos os valores de instalação (domínio, e-mails, senhas, SMTP, Handle, memória, versões) ficam em
`udf.env`. Os scripts se recusam a rodar enquanto houver campos `TROCAR`.

### RN-32 ✅ Instalação reproduzível
Os scripts `scripts/01` a `05` instalam tudo do zero e podem ser executados de novo para aplicar
mudanças (ver tabela "Para mudar algo depois" no `README.md`).

---

## 10. Pendências

### 10.1 Infraestrutura (TI)
| ID | Pendência | Bloqueia produção? |
|---|---|:-:|
| P-01 | Servidor Ubuntu 24.04 (4 vCPU, 8–16 GB RAM, disco = acervo × 2) com acesso SSH | ✅ |
| P-02 | Domínio (ex.: `repositorio.udf.edu.br`) apontando para o servidor; portas 80/443 | ✅ |
| P-03 | Dados do SMTP institucional (cadastro, senha, avisos de depósito) | ✅ |
| P-16 | Destino do backup externo (outro servidor ou storage) | ✅ |
| P-18 | Rodar a instalação primeiro em homologação: os scripts de produção ainda **não foram executados em servidor real** | ✅ |

### 10.2 Conteúdo e decisões (biblioteca, coordenação, jurídico)
| ID | Pendência | Responsável | Bloqueia? |
|---|---|---|:-:|
| P-04 | Lista oficial de escolas e cursos (substituir o exemplo; ver RN-02) | Biblioteca / Secretaria | ✅ |
| P-05 | Política do repositório: o que entra (só TCCs aprovados? nota mínima? especialização?), prazos e responsáveis | Biblioteca | ✅ |
| P-06 | Aprovação dos textos jurídicos: termo de autorização, Termos de Uso, Política de Privacidade (e atualizar a data "Última atualização") | Jurídico + Biblioteca | ✅ |
| P-07 | E-mail do Encarregado de Dados (DPO) e revisão da Política de Privacidade | Encarregado de Dados | ✅ |
| P-08 | Registrar prefixo Handle em handle.net (ou decidir começar sem) **antes** da migração | Biblioteca | ✅ para migrar |
| P-09 | Quem deposita (aluno, coordenação ou biblioteca) e quem revisa em cada curso | Biblioteca / Coordenações | ✅ |
| P-11 | Logo (SVG) e cores oficiais | Comunicação | |
| P-12 | Autorização dos autores do acervo legado (sem ela, PDF restrito) | Biblioteca | |
| P-13 | Prazo máximo de embargo aceito pela instituição | Biblioteca / Jurídico | |

### 10.3 Dados acadêmicos
| ID | Pendência | Situação |
|---|---|---|
| P-14 | **Banca e nota**: hoje, provavelmente, preenchidas **à caneta** na folha de aprovação. **Decisão (31/10/2026): preenchimento manual por enquanto**; a biblioteca vai confirmar a prática. Nota **não** é registrada no sistema. | Aguardando confirmação |
| P-15 | **Data exata da defesa**: os PDFs analisados trazem a folha de aprovação em branco, então só o ano é extraído. Avaliar outra fonte (atas, sistema acadêmico). | Em aberto |
| P-19 | **Orientador divergente** entre folha de rosto e folha de aprovação (caso real no TCC GUTO): definir qual vale e orientar os cursos a revisar o PDF final. | Em aberto |

### 10.4 Melhorias futuras (não bloqueiam)
| ID | Pendência |
|---|---|
| P-10 | Login institucional (LDAP, Microsoft ou Google) em vez de senha própria |
| P-17 | Cadastro no Oasisbr/IBICT, OpenDOAR e Google Search Console após a publicação |
| P-20 | Estatísticas por país (base GeoLite, gratuita com cadastro) |
| P-21 | Versão em inglês dos Termos de Uso (exige alteração no código da interface; ver RN-20) |

---

## 11. Decisões e ocorrências registradas

| Data | Decisão / ocorrência |
|---|---|
| 31/10/2026 | Adotado DSpace **10.1** (versão estável vigente), em vez da 9.x prevista inicialmente |
| 31/10/2026 | Ambiente de teste em Docker isolado do projeto `guto` (rede, volumes e portas próprios) |
| 31/10/2026 | Contas criadas com idioma `pt_BR` bloqueavam o usuário logado (CORS); corrigido para `pt-BR` (RN-06) |
| 31/10/2026 | Contrato de Usuário Final **mantido** (não desativado), traduzido e renomeado para **Termos de Uso** |
| 31/10/2026 | Página da escola abre na lista de cursos; busca restrita a TCCs (RN-15, RN-16) |
| 31/10/2026 | Kit de migração ajustado a PDFs reais gerados pelo Google Docs (leitura com layout preservado) |
| 31/10/2026 | Banca e nota: preenchimento manual por enquanto (P-14) |

---

## 12. Mapa de arquivos

| Assunto | Arquivo |
|---|---|
| Variáveis de instalação | `udf.env` (copiado de `udf.env.exemplo`; fora do Git) |
| Configuração do DSpace | `backend/local.cfg` |
| Formulário e listas controladas | `backend/submission-forms.xml` |
| Etapas do depósito | `backend/item-submission.xml` |
| Termo de autorização | `backend/default.license` |
| Termos de Uso | `backend/termos-de-uso.html` |
| Campos de metadados da UDF | `backend/registries/udf-metadados.xml` |
| Escolas e cursos | `backend/estrutura-comunidades.xml` |
| Filtros e regras de busca | `scripts/aplicar-discovery.py` |
| Interface: configuração | `frontend/config.prod.yml` |
| Interface: cores, página inicial, traduções, Política de Privacidade | `frontend/tema/` |
| Correções de bugs do DSpace | `frontend/correcoes/aplicar-correcoes.sh` |
| Instalação (produção) | `scripts/01…05`, `scripts/instalar-tudo.sh` |
| Servidor (serviço, Nginx, backup, cron) | `servidor/` |
| Ambiente de teste | `docker/` |
| Migração do acervo | `migracao/` |
