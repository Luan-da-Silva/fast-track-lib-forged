# Padrões do Projeto — Kunumi Agent Framework

## Visão Geral

Este repositório deve emergir da transformação como um framework Python de orquestração de agentes **instalável, modular e produtizável**, organizado em dois estratos distintos: um `core` enxuto e independente, e `extras` opcionais instaláveis sob demanda via grupos de dependência do `pyproject.toml`. O modelo de qualidade aplicado está ancorado nos sub-atributos de **manutenibilidade** (modularidade — core independente dos extras; modificabilidade — interfaces construídas por injeção de dependência; testabilidade — sem efeitos colaterais ocultos; analisabilidade — logs com contexto de decisão), **portabilidade** (Python 3.11 obrigatório, gerenciado exclusivamente via `uv`) e **confiabilidade** (cobertura de testes ≥ 80% no core, notificações de deprecação explícitas antes de qualquer remoção, não-regressão verificada antes de toda transformação) da norma ISO/IEC 25010. A **observabilidade** via `loguru` é requisito estrutural do domínio — agentes devem registrar decisões de forma rastreável como atributo de publicação futura —, não um requisito de qualidade genérico.

---

## Regras

### Estilo de código

1. Todas as funções e métodos públicos carregam type hints completos (parâmetros e retorno). Verificado por: `uv run mypy --strict src/` com saída 0.
2. Todas as funções e métodos públicos carregam docstrings no estilo **NumPy**. Verificado por: `uv run ruff check --select D src/` com saída 0 (convenção `numpy` declarada em `pyproject.toml` → `[tool.ruff.lint.pydocstyle] convention = "numpy"`).
3. Complexidade ciclomática ≤ 10 por função. Verificado por: `uv run radon cc -n C src/` retorna vazio.
4. Nenhum marcador `TODO` / `FIXME` em arquivos fora de `tests/`. Verificado por: `grep -rn "TODO\|FIXME" src/` retorna vazio.
5. Nenhuma abstração desnecessária no `core` — cada camada de indireção deve ter justificativa rastreável ao brief ou a uma ADR em `docs/adr/`. Verificado por: revisão humana obrigatória pelo PM antes de avançar para a Skill 11.

### Construção para verificação

6. Lógica de negócio é desacoplada de I/O (arquivo, rede, LLM, banco de dados) em todo módulo do `core`. Extras podem encapsular I/O, mas devem expor interfaces injetáveis no `core`. Verificado por: nenhuma função do `core` instancia conexões externas diretamente — instâncias são recebidas por parâmetro ou fábrica. Evidenciado por: `grep -rn "requests\.\|httpx\.\|neo4j\.\|mem0" src/core/` retorna vazio.
7. Sem estado mutável global fora de singletons explicitamente declarados e documentados com comentário `# singleton: <razão>`. Verificado por: `uv run ruff check --select PLW0603 src/` com saída 0.
8. Configuração de agentes é lida exclusivamente de arquivos YAML; schemas YAML são validados por modelos Pydantic na fronteira de entrada antes de qualquer uso. Verificado por: cada ponto de entrada de configuração tem modelo Pydantic correspondente e pelo menos um test case com input inválido.

### Segurança

9. Todos os inputs externos (CLI, arquivo YAML, variáveis de ambiente, resposta de LLM) são validados na fronteira antes de uso, sem propagação de dado bruto para lógica interna. Verificado por: cada ponto de entrada identificado na Skill 2 possui pelo menos um test case com input negativo em `tests/unit/` ou `tests/integration/`.
10. Dependências auditadas para CVEs de severidade HIGH ou CRITICAL. Verificado por: `uv run pip-audit --fail-on HIGH` com saída 0.
    - **Waiver documentado (LiteLLM)**: a versão atual do LiteLLM está pinada devido a CVE recente. Atualização requer validação de segurança explícita pelo PM antes de execução. Versão pinada, CVE referenciado, justificativa e responsável pela validação futura devem estar registrados em `docs/security-waivers.md` e na ADR `docs/adr/0002-litellm-version-pin.md`.
11. Licenças de dependências compatíveis com a licença do projeto. Verificado por: `uv run pip-licenses --fail-on GPL-2.0,GPL-3.0,AGPL-3.0` com saída 0. `[default — lista de licenças incompatíveis a confirmar com PM após Skill 1]`
12. Sem segredos, credenciais ou PII hardcodados em nenhum arquivo do repositório. Verificado por: `detect-secrets scan` com saída 0.
13. Handlers de exceção não suprimem erros silenciosamente: cada bloco `except` loga a exceção com contexto via `loguru` (`logger.exception(...)` ou `logger.error(...)`) antes de re-raise ou retorno de erro tipado. Verificado por: `grep -rn "except.*:\s*$" src/` — cada ocorrência identificada tem `logger.` na linha imediatamente seguinte; `grep -rn "except.*pass" src/` retorna vazio.

### Observabilidade (requisito estrutural de domínio)

14. Nenhum `print()` em arquivos fora de `tests/`. Verificado por: `grep -rn "print(" src/` retorna vazio.
15. Todos os logs usam `loguru` com nível apropriado (DEBUG / INFO / WARNING / ERROR / CRITICAL). `logging` da stdlib é proibido nos módulos do projeto. Verificado por: `grep -rn "^import logging\|^from logging import" src/` retorna vazio.
16. Toda chamada externa (LLM, banco de dados, memória, ferramenta) é encapsulada em log DEBUG na entrada e INFO ou ERROR na saída, com identificação do agente e da skill acionada. Verificado por: inspeção manual confirma cobertura nos adaptadores externos — `grep -rn "logger\." src/` — durante a Skill 11.

### Gerenciamento de configuração

17. Todos os valores específicos de ambiente são lidos de variáveis de ambiente; `.env.example` documenta cada variável com descrição e exemplo seguro. Verificado por: `grep -rn 'os\.environ\["' src/` — cada ocorrência tem entrada correspondente em `.env.example`.
18. Todas as dependências declaradas em `[project.dependencies]` (core) e `[project.optional-dependencies]` (extras) no `pyproject.toml` com versões pinadas (`==`). O `aisuite` (fork interno Kunumi) é declarado como dependência local ou via URL direta — **não substituído por equivalente público**. Verificado por: `grep -n ">=" pyproject.toml` retorna vazio (exceto intervalos com comentário inline justificando a flexibilidade).

### Retrocompatibilidade e commits

19. Nenhuma classe ou função pública é removida durante esta transformação — apenas marcada com `warnings.warn("<símbolo> está deprecado. Use <substituto>.", DeprecationWarning, stacklevel=2)` e documentada na docstring NumPy com a seção `.. deprecated::`. Verificado por: `git diff` não contém remoções (`-`) de símbolos públicos sem `@deprecated` correspondente adicionado (`+`) no mesmo commit.
20. Commits seguem [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `refactor:`, `chore:`, `docs:`, `test:`, `deprecate:`. Cada commit é atômico — uma mudança lógica por commit. Verificado por: `git log --oneline` — revisão manual confirma conformidade. Sem CI/CD automatizado neste escopo — ver waiver abaixo.

**Waiver — CI/CD**: pipelines automatizados estão explicitamente fora do escopo desta transformação (requisito do brief). Conventional commits atômicos e o portão de verificação manual (Skill 11) são os substitutos de qualidade neste ciclo. Este waiver deve ser revisitado quando o time tiver capacidade para implementar CI.

---

## Barra de Qualidade

O agente deve **parar e escalar ao PM** se qualquer critério abaixo não for atingido. Auto-correção seguida de re-execução não é permitida na Skill 11.

| Critério | Ferramenta | Limiar |
|---|---|---|
| Cobertura unitária — core | `uv run pytest --cov=src/core --cov-fail-under=80 tests/unit/` | ≥ 80% por módulo do `core` |
| Cobertura de integração | `uv run pytest --cov=src --cov-fail-under=60 tests/integration/` | ≥ 60% nas fronteiras de módulo |
| Não-regressão | `uv run pytest` (suite completa) | 100% de aprovação antes de qualquer nova adição |
| Análise estática | `uv run mypy --strict src/` | 0 erros |
| Linting + docstrings | `uv run ruff check src/` | 0 erros |
| Complexidade | `uv run radon cc -n C src/` | 0 funções acima do limiar |
| Segurança de dependências | `uv run pip-audit --fail-on HIGH` | 0 CVEs HIGH/CRITICAL (LiteLLM: waiver em `docs/security-waivers.md`) |
| Segredos | `detect-secrets scan` | 0 achados |