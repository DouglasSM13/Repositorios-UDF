# Kit de migração do acervo de TCCs

Transforma uma pasta de PDFs soltos (um PDF por TCC) em itens do repositório, em 3 etapas:

```
PDFs ──(1) extrair──▶ planilha.xlsx ──(revisão da biblioteca)──▶ (2) gerar pacotes ──▶ (3) importar no DSpace
```

| Etapa | Onde roda | O que faz |
|---|---|---|
| 1. `etapa1_extrair.py` | qualquer computador com Python | lê capa, folha de rosto, folha de aprovação e resumo de cada PDF e pré-preenche a planilha |
| Revisão | Excel | a biblioteca confere cada linha com o PDF aberto e marca "Revisado? = sim" |
| 2. `etapa2_gerar_pacotes.py` | qualquer computador com acesso à API do DSpace | valida a planilha e gera os pacotes de importação, já associados ao curso |
| 3. `etapa3_importar.sh` | servidor do DSpace | importa os pacotes e extrai o texto dos PDFs para a busca |

## Preparação (uma vez)

Instale o Python 3.10+ (no Windows, marque "Add Python to PATH") e, nesta pasta:

```
pip install -r requirements.txt
```

## Etapa 1: extrair

```
python etapa1_extrair.py "C:\acervo\pdfs" "C:\acervo\lote1.xlsx"
```

O que o programa tenta encontrar em cada PDF:

| Campo | Onde procura |
|---|---|
| Título e autor(es) | folha de rosto (linhas antes de "Trabalho de Conclusão de Curso apresentado..."), sem a matrícula ao lado do nome; ou propriedades do PDF |
| Orientador / Coorientador | linha "Orientador(a): Prof. Dr. ..." (mesma linha ou a seguinte); avisa se a folha de aprovação traz outro nome |
| Banca | nomes após "BANCA EXAMINADORA", exceto orientadores |
| Data de defesa | "Aprovado em: 28/11/2023" ou "15 de março de 2022"; senão, o ano da capa |
| Curso | "Curso de ..." ou "grau de Bacharel em ...", comparado com a lista oficial de cursos |
| Resumo, abstract, palavras-chave | seções RESUMO/ABSTRACT e linhas "Palavras-chave:" / "Keywords:" |

Nomes são convertidos para **Sobrenome, Nome** (ex.: "MARIA DA SILVA SANTOS" → "Santos, Maria da Silva"),
e títulos acadêmicos (Prof., Dr., Ma., Esp.) são removidos.

A coluna **Extração automática** diz o que faltou ou precisa de atenção. PDFs escaneados (imagem, sem
texto) aparecem como "SEM TEXTO". Aplique OCR antes (ex.: [OCRmyPDF](https://ocrmypdf.readthedocs.io/))
e rode de novo, ou preencha manualmente.

## Revisão (biblioteca)

Abra a planilha no Excel. A aba **LEIA-ME** tem as regras. O essencial:

- Confira **todos** os campos com o PDF aberto: a extração é automática e pode errar.
- Células **amarelas** = campo obrigatório vazio.
- Vários valores na mesma célula: separe com `||` (ex.: `Silva, Maria || Souza, João`).
- Curso, tipo, idioma, licença etc.: escolha na lista da célula.
- **Direitos autorais:** sem termo de autorização assinado, marque "Autorização do autor? = não" e
  "Acesso ao PDF = restrito". O TCC aparece no repositório (título, autor, resumo), mas o PDF fica
  visível só para administradores. Quando a autorização chegar, libere o acesso pela interface.
- Ao terminar uma linha, mude **Revisado?** para **sim**. Só linhas revisadas são importadas.

Dica: divida acervos grandes em lotes (por curso ou por ano), uma planilha por lote.

## Etapa 2: gerar pacotes

```
python etapa2_gerar_pacotes.py "C:\acervo\lote1.xlsx" "C:\acervo\pdfs" "C:\acervo\pacotes-lote1" --api https://repositorio.udf.edu.br/server
```

- Linhas com erro (campo vazio, nome fora do formato, curso inexistente, PDF não encontrado...) **não**
  são geradas. Elas aparecem na tela e no relatório `pacotes-lote1-relatorio.csv`. Corrija a planilha e
  rode de novo numa pasta de saída nova.
- O curso de cada linha é associado à coleção de mesmo nome no DSpace, por isso as coleções precisam
  existir antes (o script `05-pos-instalacao.sh` já as cria).

## Etapa 3: importar (no servidor)

Copie a pasta de pacotes para o servidor e rode:

```bash
sudo bash migracao/etapa3_importar.sh ~/pacotes-lote1 admin@udf.edu.br
```

Os itens são publicados direto (sem passar pelo fluxo de revisão) e o script mostra o comando para
**desfazer o lote inteiro**, se necessário:

```bash
sudo -u dspace /dspace/bin/dspace import --delete --mapfile=/dspace/imports/lote-AAAAMMDD-HHMMSS.map
```

### No ambiente de teste (Docker)

```bash
docker cp "C:\acervo\pacotes-lote1" udf-dspace:/tmp/lote1
docker exec udf-dspace /dspace/bin/dspace import --add --eperson=admin@udf.teste --source=/tmp/lote1 --mapfile=/tmp/lote1.map
```

(No Git Bash, rode antes `export MSYS_NO_PATHCONV=1`.)

## Recomendações

1. **Faça um lote piloto** de 10 a 20 TCCs, confira no site e só depois siga com o restante.
2. Importe o acervo **depois** de definir o prefixo Handle definitivo: os links permanentes são gerados na importação.
3. Guarde a planilha revisada de cada lote junto com o arquivo `.map`: é o registro do que foi migrado.
