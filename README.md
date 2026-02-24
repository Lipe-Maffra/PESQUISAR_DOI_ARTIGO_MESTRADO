# Auditor de DOI (Mestrado)

Ferramenta para extrair DOIs de arquivos `.docx`, `.pdf` ou `.txt`, validar na API da Crossref e fazer um duplo check de compatibilidade da referencia.

## 1. Pré-requisitos

- Windows com **CMD**
- Python 3.10+ instalado
- Internet ativa (para consultar Crossref)

Para verificar Python no CMD:

```bat
python --version
```

Se não funcionar, instale o Python e marque a opção **Add Python to PATH**.

## 2. Entrar na pasta do projeto

No CMD:

```bat
cd "C:\Users\User\OneDrive\Área de Trabalho\Projeto pai\Mestrado_pai"
```

## 3. Criar e ativar ambiente virtual (.venv)

### Criar

```bat
python -m venv .venv
```

### Ativar (CMD)

```bat
.venv\Scripts\activate
```

Quando ativar, normalmente aparece `(.venv)` no começo da linha do terminal.

## 4. Instalar dependências

Como ainda não há `requirements.txt`, instale direto:

```bat
pip install requests python-docx pypdf
```

Opcional (confirmar instalação):

```bat
pip list
```

## 5. Preparar arquivo para auditoria

Coloque o arquivo que deseja auditar dentro da pasta `trabalho`.

Exemplo:

- `trabalho\dissertacao.docx`

## 6. Executar a ferramenta (modo recomendado)

Use o atalho `main.py`, passando somente o nome do arquivo que está na pasta `trabalho`:

```bat
python src\main.py dissertacao.docx
```

Também funciona com espaços no nome:

```bat
python src\main.py "claudio dissertacao final versao1 Daiane.docx"
```

## 7. Executar direto o auditor (modo alternativo)

Se quiser passar caminho completo do arquivo:

```bat
python src\doi_audit.py "C:\caminho\arquivo.docx"
```

Aceita: `.docx`, `.pdf`, `.txt`.

## 8. Saída gerada

Após rodar, serão criados 2 arquivos dentro da pasta `resultados` (na raiz do projeto):

- `resultados\arquivo.doi_audit.txt`
- `resultados\arquivo.doi_audit.csv`

Além disso, o terminal mostra:

- quantidade de DOIs encontrados
- `OK`: DOI existe e o contexto da referencia parece compativel (titulo/ano/autores)
- `SUSPEITO`: DOI existe, mas o contexto nao parece bater (possivel referencia errada)
- `INCONCLUSIVO`: DOI existe, mas nao houve evidencias suficientes para confirmar
- `INVALIDO`: DOI nao encontrado/erro na Crossref

## 9. Encerrar ambiente virtual

Quando terminar:

```bat
deactivate
```

## 10. Problemas comuns

- `ModuleNotFoundError`: ambiente virtual não ativado ou dependências não instaladas.
- `Arquivo nao encontrado`: arquivo não está na pasta `trabalho` (quando usar `main.py`) ou nome está diferente.
- `Falha de rede/timeout`: sem internet ou instabilidade ao consultar Crossref.
- `SUSPEITO`: revise manualmente a referencia e o DOI, pois pode haver DOI correto para artigo diferente.

---

Se quiser, o próximo passo é criar um `requirements.txt` para facilitar instalação com:

```bat
pip install -r requirements.txt
```
