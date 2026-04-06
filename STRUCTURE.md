# Estrutura do Repositório — Kunumi Agent Framework

## Árvore de Diretórios

> **Nota**: nomes de pacote (`<package_name>`) e grupos de extras são propostos aqui como placeholder. A lista definitiva é produzida pela Skill 1 (engenharia reversa), validada pelo PM antes da execução da Skill 4.

```
<repo-root>/
├── src/
│   └── <package_name>/               # nome do pacote a confirmar com PM
│       ├── __init__.py               # re-exports apenas do core; __all__ explícito
│       ├── core/                     # instalação base — sem extras, sem LangChain
│       │   ├── __init__.py           # __all__ explícito; zero wildcard re-exports
│       │   ├── agent.py              # classe(s) base de agente
│       │   ├── config.py             # carregamento e validação YAML via Pydantic
│       │   ├── skills.py             # interface de skills/ferramentas (Protocol)
│       │   ├── memory.py             # interface de memória (Protocol — sem implementação)
│       │   ├── react.py              # implementação ReAct migrada do legado
│       │   └── _logging.py           # configuração global do loguru (prefixo _ = interno)
│       └── extras/                   # instalação opt-in por grupo
│           ├── memory/               # [memory] — mem0ai, neo4j, langchain-neo4j
│           │   ├── __init__.py       # __all__ explícito
│           │   └── mem0.py           # adaptador mem0ai isolado do core
│           ├── data/                 # [data] — pandas, duckdb
│           │   ├── __init__.py
│           │   └── ...
│           ├── nlp/                  # [nlp] — spacy, sentence-transformers, bertopic
│           │   ├── __init__.py
│           │   └── ...
│           ├── docs_processing/      # [docs] — docling
│           │   ├── __init__.py
│           │   └── ...
│           └── big_data/             # [bigdata] — pyspark, kaggle
│               ├── __init__.py
│               └── ...
├── tests/
│   ├── unit/                         # testes unitários por módulo do core
│   │   ├── test_agent.py
│   │   ├── test_config.py
│   │   ├── test_skills.py
│   │   └── ...
│   ├── integration/                  # testes de fronteira entre módulos
│   │   └── ...
│   └── conftest.py                   # fixtures compartilhadas; sem imports entre arquivos de test
├── notebooks/                        # preservados intactos; não modificar sem diff de API
├── docs/
│   ├── adr/                          # Architecture Decision Records
│   │   ├── template.md               # Status / Contexto / Decisão / Consequências
│   │   ├── 0001-core-extras-split.md # decisão de separação core/extras
│   │   └── 0002-litellm-version-pin.md # pin do LiteLLM por CVE
│   ├── reverse-engineering.md        # produzido na Skill 1; assinado pelo PM
│   ├── impact-map.md                 # produzido na Skill 2
│   ├── baseline-test-report.md       # produzido na Skill 3
│   ├── api-diff.md                   # antes/depois da API pública (Skill 1 → Skill 6)
│   ├── security-waivers.md           # waiver LiteLLM e outros waivers de segurança
│   └── verification-report.md        # produzido na Skill 11
├── pyproject.toml                    # manifesto canônico; uv; extras declarados
├── uv.lock                           # lockfile gerado pelo uv; comitado no repo
├── .env.example                      # todas as variáveis de ambiente documentadas
├── .python-version                   # conteúdo: "3.11"
├── README.md                         # propósito, setup, uso, env vars, grupos de extras
└── CHANGELOG.md                      # seção [Unreleased] pré-populada
```

---

## Regras

1. **Separação core/extras é inviolável**: nenhum módulo de `core/` importa de `extras/`. O inverso é permitido. Verificado por: `grep -rn "from.*extras\|import.*extras" src/core/` retorna vazio.
2. **Extras são independentes entre si**: nenhum extra importa de outro extra. Verificado por: inspeção de imports cruzados entre subdiretórios de `extras/`. `[default — não explicitado no brief; premissa de modularidade ISO/IEC 25010]`
3. **`langchain*` e `mem0ai` são proibidos no `core`**: qualquer import desses pacotes fora de `extras/memory/` é condição de halt. Verificado por: `grep -rn "langchain\|mem0ai" src/core/` retorna vazio.
4. **Nada que lembre LangChain no `core`**: proibido introduzir `Chain`, `Runnable`, hierarquias de composição implícita ou qualquer abstração de conveniência sem justificativa de valor proporcional. Cada nova abstração exige ADR em `docs/adr/`.
5. **Sem notebooks soltos na raiz**: todos os notebooks residem em `notebooks/`. Verificado por: `find . -maxdepth 1 -name "*.ipynb"` retorna vazio.
6. **Sem scripts soltos na raiz**: scripts utilitários vão em `scripts/` (se houver). Verificado por: `find . -maxdepth 1 -name "*.py"` retorna vazio.
7. **`__init__.py` com `__all__` explícito obrigatório**: proibido wildcard re-export. Verificado por: `grep -rn "from .* import \*" src/` retorna vazio.
8. **`uv.lock` comitado**: o lockfile deve estar no controle de versão. Verificado por: `git ls-files uv.lock` retorna o arquivo.
9. **Notebooks são read-only durante a transformação**: só são modificados se a API pública mudar e o diff for exposto em `docs/api-diff.md`. Verificado por: `git diff --name-only notebooks/` retorna vazio ao final de cada skill que não seja a Skill 6.

---

## Artefatos Obrigatórios

Arquivos vazios não são aceitos. Cada artefato deve ter conteúdo mínimo conforme descrito.

| Artefato | Conteúdo mínimo obrigatório |
|---|---|
| `README.md` | Propósito do framework; instalação via `uv add`; uso básico com exemplo YAML; tabela de variáveis de ambiente; lista de grupos de extras com descrição |
| `CHANGELOG.md` | Seção `[Unreleased]` pré-populada com resumo desta transformação |
| `.env.example` | Todas as variáveis de ambiente com descrição de propósito e valor seguro de exemplo |
| `.python-version` | Conteúdo literal: `3.11` |
| `pyproject.toml` | `[project.dependencies]` (core, versões pinadas `==`) + `[project.optional-dependencies]` (um grupo por extra, versões pinadas `==`) |
| `uv.lock` | Gerado por `uv lock`; deve refletir o estado final do `pyproject.toml` |
| `docs/adr/template.md` | Seções: Status / Contexto / Decisão / Consequências |
| `docs/adr/0001-core-extras-split.md` | ADR completo da separação core/extras (status, contexto, decisão, consequências) |
| `docs/adr/0002-litellm-version-pin.md` | ADR do pin do LiteLLM: versão exata pinada, CVE referenciado, justificativa, condições para atualização |
| `docs/security-waivers.md` | Waiver LiteLLM: versão, CVE, motivo do pin, responsável pela validação futura, data da revisão |

**Waiver — `.github/workflows/ci.yml`**: pipelines de CI/CD estão explicitamente fora do escopo desta transformação (requisito do brief, Regra 20 do CLAUDE.md). Este artefato não é obrigatório neste ciclo.

---

## API Pública do Pacote

A lista definitiva de símbolos públicos é produzida pela Skill 1 e validada pelo PM. O contrato estrutural aplicável desde já:

- `core/__init__.py` exporta **apenas** os símbolos destinados ao consumidor final (pesquisadores).
- Símbolos legados mantidos por retrocompatibilidade devem ter `@deprecated` e **não** aparecer no `__all__` do pacote raiz após a transição — ficam acessíveis via import direto do módulo legado.
- Cada extra expõe sua API em `extras/<extra>/__init__.py` com `__all__` explícito; o pacote raiz não re-exporta símbolos de extras.
- A estrutura de configuração YAML (`client / role / skills / memory`) é preservada ou evoluída com retrocompatibilidade total — qualquer mudança de schema é bloqueante e exige validação do PM.