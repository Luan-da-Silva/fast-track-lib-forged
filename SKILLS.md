# Skills de Transformação — Kunumi Agent Framework

Skills executam **estritamente nesta ordem**. Nenhuma skill começa antes que a anterior tenha produzido todos os seus artefatos e satisfeito suas condições de halt. Ciclo de vida: **Analisar → Projetar → Construir → Verificar**.

---

## Skill 1 — Engenharia Reversa

**O que faz**: Mapeia o repositório no estado atual — módulos, classes e funções públicas, dependências internas (grafo de imports), dependências externas por módulo, fluxos principais de execução (incluindo ReAct legado), estrutura de configuração YAML vigente, e notebooks existentes como referência de interface-alvo. **Nenhum arquivo de produção é modificado nesta skill.**

**Entrada**: Repositório no estado atual (migração parcial, estado inconsistente).

**Saída**:
- `docs/reverse-engineering.md`: inventário completo com — (a) lista de módulos e seus símbolos públicos; (b) grafo de imports internos; (c) dependências externas agrupadas por módulo (candidatos a extras identificados); (d) fluxos de execução dos agentes; (e) estrutura YAML de configuração atual com exemplo anotado; (f) lista de notebooks e quais símbolos públicos cada um utiliza; (g) seção `#pendencias` para dúvidas a resolver com o PM.
- `docs/api-diff.md` (stub): coluna "API Antes" preenchida com todos os símbolos públicos identificados; coluna "API Depois" vazia.
- **Validação obrigatória**: o PM deve revisar e confirmar `docs/reverse-engineering.md` antes de qualquer avanço.

**Condição de halt**:
- Um módulo, fluxo ou dependência não pode ser compreendido sem consulta ao PM → registrar dúvida em `docs/reverse-engineering.md#pendencias` e pausar até resposta. Não especular sobre comportamento tribal.
- A confirmação do PM não foi obtida explicitamente → não avançar para Skill 2.

---

## Skill 2 — Análise de Impacto

**O que faz**: A partir do inventário da Skill 1, identifica pontos de entrada públicos, contratos externos (schemas YAML, formatos de arquivo, interfaces LLM, interfaces de memória), consumidores downstream (notebooks), e áreas de risco para a transformação. Propõe a separação core/extras com justificativa por módulo e os nomes de pacote e grupos de extras.

**Entrada**: `docs/reverse-engineering.md` (confirmado pelo PM).

**Saída**: `docs/impact-map.md` com:
- Lista de pontos de entrada públicos e seus contratos (schema de input/output)
- Módulos sem cobertura de testes e sem contrato documentado → lista de risco explícita
- Mapa notebooks → símbolos públicos utilizados (referência cruzada para Skill 6)
- Proposta de separação core/extras por módulo com justificativa
- Proposta de nomes de pacote e grupos de extras (ex.: `[memory]`, `[data]`, `[nlp]`, `[docs]`, `[bigdata]`)
- Seção `#bloqueios` para dependências implícitas que possam impedir movimentação de módulos

**Condição de halt**:
- Uma dependência crítica do core não tem cobertura de testes nem contrato documentado → registrar em `docs/impact-map.md#riscos` e aguardar decisão do PM antes de prosseguir.
- A proposta de separação core/extras não foi validada pelo PM → não avançar para Skill 4.

---

## Skill 3 — Baseline de Não-Regressão

**O que faz**: Executa a suite de testes existente **antes de qualquer modificação de código** e registra o resultado como linha de base imutável. Nenhum arquivo de produção é alterado.

**Entrada**: Repositório no estado atual; suite de testes existente (se houver).

**Saída**: `docs/baseline-test-report.md` com:
- Data e hash do commit verificado
- Contagem: total de testes / aprovados / reprovados / pulados
- Cobertura atual por módulo (se mensurável via `uv run pytest --cov`)
- Lista de falhas existentes com causa raiz documentada (se houver)
- Seção `#ausencia-de-testes` se não houver suite — registra ausência explicitamente

**Condição de halt**:
- A suite existente tem falhas → **não prosseguir para Skill 4**. Registrar causa raiz em `docs/baseline-test-report.md#falhas`. Escalar ao PM para decisão binária: (a) corrigir as falhas pré-existentes antes de transformar, ou (b) documentar como falhas conhecidas pré-existentes com waiver explícito assinado pelo PM no próprio arquivo.
- Não há suite de testes → registrar ausência; avançar apenas com waiver explícito do PM documentado em `docs/baseline-test-report.md`.

---

## Skill 4 — Refatoração Estrutural

**O que faz**: Aplica o layout definido em `STRUCTURE.md` ao repositório. Separa `core` de `extras`. Isola `mem0ai` e `langchain-neo4j` no grupo `[memory]`. Cria todos os artefatos obrigatórios com conteúdo mínimo. Atualiza `pyproject.toml` com a estrutura de grupos de extras validada na Skill 2.

**Entrada**: `docs/impact-map.md` (validado pelo PM); repositório pós-Skill 3.

**Saída**:
- Repositório com layout exato definido em `STRUCTURE.md`
- `pyproject.toml` com `[project.dependencies]` (core) e `[project.optional-dependencies]` (extras), versões pinadas `==`
- `docs/adr/0001-core-extras-split.md` completo
- Todos os artefatos obrigatórios de `STRUCTURE.md` criados com conteúdo mínimo (arquivos vazios causam halt na Skill 11)
- `grep -rn "langchain\|mem0ai" src/core/` retorna vazio
- Cada movimentação de módulo em commit atômico: `refactor: move <módulo> to <destino>`

**Condição de halt**:
- Mover um módulo quebraria um import não resolvível por busca-e-substituição automática → **não executar o movimento**. Registrar em `docs/impact-map.md#bloqueios` e escalar ao PM.
- Qualquer import de `langchain*` ou `mem0ai` persiste em `src/core/` após a movimentação → halt imediato.
- Nomes de pacote ou grupos de extras não foram validados pelo PM → não criar a estrutura de diretórios definitiva.

---

## Skill 5 — Deprecation Notices

**O que faz**: Aplica `warnings.warn("<símbolo> está deprecado. Use <substituto>.", DeprecationWarning, stacklevel=2)` em todas as classes e funções públicas legadas que possuem equivalente novo, identificadas na Skill 1. Atualiza docstrings com seção `.. deprecated::`. **Não remove nada. Não reescreve lógica interna.**

**Entrada**: `docs/reverse-engineering.md`; `docs/api-diff.md` (coluna "API Antes").

**Saída**:
- Arquivos modificados com `warnings.warn(...)` aplicado nos símbolos legados
- `docs/api-diff.md` com coluna "API Depois" parcialmente preenchida (símbolos deprecados marcados)
- Seção `docs/api-diff.md#pendentes` para símbolos legados sem substituto identificado
- Cada deprecation em commit atômico: `deprecate: <símbolo> → use <substituto>`

**Condição de halt**:
- Um símbolo legado não tem equivalente novo identificado → **não aplicar `@deprecated` sem substituto definido**. Registrar em `docs/api-diff.md#pendentes` e consultar PM antes de qualquer marcação.

---

## Skill 6 — Hardening de Código

**O que faz**: Aplica type hints completos em todas as assinaturas públicas, docstrings NumPy em toda API pública do `core`, e convenções de nomenclatura. Desacopla lógica de negócio de I/O onde violações forem encontradas no `core`. **Não reescreve lógica interna dos agentes. Não altera comportamento observável.**

**Entrada**: Repositório pós-Skill 5; `docs/reverse-engineering.md`; `docs/impact-map.md` (mapa notebooks → símbolos).

**Saída**:
- Arquivos modificados com type hints, docstrings NumPy e naming conventions
- `uv run mypy --strict src/` com saída 0
- `uv run ruff check src/` com saída 0
- `docs/api-diff.md` completo (coluna "API Depois" finalizada para todos os símbolos)
- Se algum notebook foi afetado por mudança de API: diff antes/depois exposto em `docs/api-diff.md#notebooks` e notebooks atualizados com commit atômico `fix: update notebook <nome> to new API`
- Cada módulo anotado em commit atômico: `refactor: annotate <módulo>` ou `docs: add numpy docstrings to <módulo>`

**Condição de halt**:
- Uma função tem complexidade ciclomática > 20 → **não anotar**. Registrar em `docs/reverse-engineering.md#complexidade-critica` e escalar ao PM — refatoração de lógica está fora do escopo desta transformação, mas o PM deve decidir explicitamente.
- `uv run mypy --strict src/` não alcança saída 0 após anotações → halt; registrar erros; não prosseguir para Skill 7.
- Uma mudança de type hint ou docstring altera o comportamento de um notebook identificado no mapa da Skill 2 → pausar e consultar PM antes de comitar.

---

## Skill 7 — Passagem de Segurança

**O que faz**: Valida todos os inputs externos (YAML, env vars, CLI, resposta de LLM) nos pontos de entrada identificados na Skill 2, usando modelos Pydantic como fronteira. Substitui todos os padrões `except Exception: pass` por handlers com log via `loguru`. Executa auditoria de dependências e varredura de segredos. Documenta o waiver do LiteLLM.

**Entrada**: Repositório pós-Skill 6; `docs/impact-map.md` (pontos de entrada).

**Saída**:
- Arquivos modificados com modelos Pydantic nas fronteiras de input
- Zero ocorrências de `except.*pass` em `src/`: `grep -rn "except.*pass" src/` retorna vazio
- `uv run pip-audit --fail-on HIGH` com saída 0 (ou waiver documentado)
- `detect-secrets scan` com saída 0
- `docs/adr/0002-litellm-version-pin.md` completo
- `docs/security-waivers.md` com waiver LiteLLM: versão pinada, CVE referenciado, motivo, responsável, data de revisão programada
- Cada modificação em commit atômico: `fix: validate input at <ponto-de-entrada>` ou `fix: replace silent exception in <módulo>`

**Condição de halt**:
- CVE de severidade CRITICAL encontrado em qualquer dependência além do LiteLLM (já com waiver registrado) → **não prosseguir**. Registrar em `docs/security-waivers.md` e escalar ao PM para decisão binária: mitigar (trocar versão) ou waiver explícito com justificativa documentada.
- `detect-secrets scan` retorna achados → **não prosseguir** até todos resolvidos ou marcados como falso-positivo com justificativa no arquivo `.secrets.baseline`.

---

## Skill 8 — Cobertura de Testes

**O que faz**: Adiciona testes unitários para cada função pública do `core` (mínimo: um caso happy-path + um caso de input negativo) e testes de integração para cada fronteira de módulo identificada na Skill 2. Testes de extras cobrem apenas as interfaces que expõem ao `core`.

**Entrada**: Repositório pós-Skill 7; `docs/impact-map.md`; `docs/baseline-test-report.md`.

**Saída**:
- Arquivos de teste em `tests/unit/` (por módulo do `core`) e `tests/integration/`
- `uv run pytest --cov=src/core --cov-fail-under=80 tests/unit/` com saída 0
- `uv run pytest --cov=src --cov-fail-under=60 tests/integration/` com saída 0
- Nenhum arquivo de teste importa de outro arquivo de teste: cada `test_*.py` é autocontido
- Cada conjunto de testes em commit atômico: `test: add unit tests for <módulo>` ou `test: add integration tests for <fronteira>`

**Condição de halt**:
- Uma função do `core` não pode ser testada unitariamente sem mockar toda a pilha de chamadas → **não adicionar mock de stack completo**. Isso indica violação da Regra 6 do CLAUDE.md (acoplamento I/O). Corrigir o design (dentro do escopo de hardening) antes de testar; se a correção exigir reescrita de lógica, escalar ao PM.
- Um arquivo de teste importa de outro arquivo de teste → reescrever antes de comitar.
- Cobertura do `core` não atinge 80% após todos os testes adicionados → halt; registrar módulos com gap em `docs/baseline-test-report.md#gaps`; escalar ao PM.

---

## Skill 9 — Observabilidade

**O que faz**: Substitui todos os `print()` em arquivos fora de `tests/` por chamadas `loguru` no nível correto (DEBUG / INFO / WARNING / ERROR / CRITICAL). Envolve toda chamada externa (LLM, banco de dados, memória, ferramenta) com log DEBUG na entrada e INFO ou ERROR na saída, com identificação do agente e da skill acionada.

**Entrada**: Repositório pós-Skill 8.

**Saída**:
- `grep -rn "print(" src/` retorna vazio
- `grep -rn "^import logging\|^from logging import" src/` retorna vazio
- Cada adaptador externo tem log DEBUG na entrada e INFO/ERROR na saída com contexto de agente
- Cada módulo modificado em commit atômico: `feat: add structured logging to <módulo>`

**Condição de halt**:
- Um `print()` encontra-se em lógica onde o nível de log correto não pode ser determinado sem contexto de domínio → registrar em relatório e consultar PM antes de substituir. Não usar `INFO` como nível padrão sem julgamento.

---

## Skill 10 — Travamento de Dependências

**O que faz**: Pina todas as versões de dependências no `pyproject.toml` (formato `==`). Remove pacotes não utilizados após verificar que nenhum módulo os importa. Verifica compatibilidade de licenças. Gera `uv.lock` final e comita.

**Entrada**: Repositório pós-Skill 9; `docs/security-waivers.md` (waiver LiteLLM registrado).

**Saída**:
- `pyproject.toml` com versões `==` em todas as dependências (core e extras)
- `grep -n ">=" pyproject.toml` retorna vazio (exceto com comentário inline justificando)
- `uv.lock` atualizado e comitado: `git ls-files uv.lock` retorna o arquivo
- `uv run pip-audit --fail-on HIGH` com saída 0
- `uv run pip-licenses --fail-on GPL-2.0,GPL-3.0,AGPL-3.0` com saída 0 `[default — lista a confirmar com PM]`
- Commit atômico: `chore: pin all dependency versions and update lockfile`

**Condição de halt**:
- Um pacote não tem versão estável disponível compatível com Python 3.11 → registrar e escalar ao PM para decisão.
- Licença incompatível encontrada → **não prosseguir** até resolução ou waiver documentado em `docs/security-waivers.md` com responsável e justificativa legal.
- A remoção de um pacote "não utilizado" quebra um import → **não remover**. Registrar como dependência implícita descoberta e documentar em `docs/impact-map.md#dependencias-implicitas`.

---

## Skill 11 — Portão de Verificação *(terminal — nenhuma skill executa após falha aqui)*

**O que faz**: Executa todos os critérios da Barra de Qualidade do CLAUDE.md em sequência. Cada critério deve passar. Na primeira falha: parar, emitir relatório estruturado de falha, escalar ao PM. **Proibido tentar auto-correção e re-execução.**

**Entrada**: Repositório pós-Skill 10 (completo); todos os artefatos obrigatórios de `STRUCTURE.md` presentes.

**Saída** (somente em aprovação total): `docs/verification-report.md` com:
- Data e hash do commit verificado
- Resultado (✅ / ❌) por critério
- Comando executado e saída completa de cada ferramenta
- Números de cobertura por módulo do `core` e por fronteira de integração

**Sequência de execução obrigatória** (parar na primeira falha):

| # | Critério | Comando |
|---|---|---|
| 1 | Não-regressão | `uv run pytest` |
| 2 | Cobertura unitária — core | `uv run pytest --cov=src/core --cov-fail-under=80 tests/unit/` |
| 3 | Cobertura de integração | `uv run pytest --cov=src --cov-fail-under=60 tests/integration/` |
| 4 | Análise estática | `uv run mypy --strict src/` |
| 5 | Linting + docstrings | `uv run ruff check src/` |
| 6 | Complexidade | `uv run radon cc -n C src/` |
| 7 | Segurança de dependências | `uv run pip-audit --fail-on HIGH` |
| 8 | Segredos | `detect-secrets scan` |

**Condição de halt**:
- Qualquer critério falha → parar imediatamente. `docs/verification-report.md` deve registrar: (a) critério que falhou; (b) comando exato executado; (c) saída completa da ferramenta; (d) arquivo(s) envolvido(s). Não tentar correção automática. Escalar ao PM com o relatório.
```

---

## Checklist de auto-revisão (verificação interna)

- [x] Toda regra nomeia ferramenta ou comando de verificação — nenhuma afirmação não falsificável permanece (exceto Regra 5, que explicita revisão humana pelo PM, adequada ao contexto de conhecimento tribal)
- [x] Toda skill declara entrada, artefatos de saída e condição de halt
- [x] Skills ordenadas: Analisar (1–2) → Projetar (2) → Construir (3–10) → Verificar (11)
- [x] Baseline de não-regressão (Skill 3) executa antes de qualquer modificação de código
- [x] `docs/security-waivers.md` referenciado em Skill 7, Skill 10, CLAUDE.md e STRUCTURE.md
- [x] Barra de qualidade completa: cobertura unitária + integração, análise estática, linting, complexidade, segurança, segredos
- [x] Sub-atributos ISO/IEC 25010 nomeados na visão geral: manutenibilidade (modularidade, modificabilidade, testabilidade, analisabilidade), portabilidade, confiabilidade
- [x] Todos os defaults inventados marcados com `[default — não especificado no brief]`
- [x] Portão de verificação (Skill 11) é o skill terminal — nenhuma skill executa após falha