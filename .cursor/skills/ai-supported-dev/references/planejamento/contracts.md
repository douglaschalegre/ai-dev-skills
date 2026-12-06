# Contrato único

Os campos correspondem às seções 6.1–6.3 do TDD de planejamento. A task emitida segue a seção 6.1 do TDD de implementação. Os tipos internos de listas foram concretizados para permitir validação automática.

## Entrada

| Campo | Tipo | Obrigatório | Regra |
| --- | --- | --- | --- |
| plan_id | string | Sim | Identificador estável, não vazio |
| objective | string | Sim | Resultado esperado da migração |
| repository_ref | string | Sim | Repositório de origem acessível; não é a ref de execução da task |
| source_refs | objeto[] | Sim | Cada item: ref, revision, purpose; lista não vazia |
| constraints | string[] | Não | Limites de escopo, prazo ou ambiente |
| execution_feedback | objeto | Não | Retomada: task_id, error_code e blockers. Ausente num pedido novo |

`error_code` de `execution_feedback` é `PLAN_CLARIFICATION_REQUIRED` ou `TRADEOFF_DECISION_REQUIRED`. `DIRECTION_REQUIRED` de ambiente não entra neste contrato.

O validador não verifica a existência, a legibilidade ou a revisão de um documento, nem o acesso ao repositório. O agente confere esses insumos antes da etapa que depende deles.

## Saída

Todos os campos abaixo são obrigatórios, inclusive listas vazias e valores null.

| Campo | Tipo | Regra |
| --- | --- | --- |
| plan_id | string/null | Mesmo ID da entrada; null somente se não pôde ser lido |
| status | string | READY_FOR_REVIEW, BLOCKED ou FAILED |
| summary | string | Resultado objetivo |
| plan_ref | string/null | Caminho do plano; null se não houve plano |
| decisions | objeto[] | Cada item: decision e evidence |
| tasks | objeto[] | Tasks do executor, com repository_ref do workspace de execução |
| blockers | objeto[] | Cada item: question, impact, evidence e owner |
| error_code | string/null | Código da seção 6.3 quando BLOCKED ou FAILED; null em READY_FOR_REVIEW |

### Task emitida

| Campo | Tipo | Obrigatório | Regra |
| --- | --- | --- | --- |
| task_id | string | Sim | Identificador estável |
| objective | string | Sim | Entrega verificável |
| scope | string[] | Sim | Componentes autorizados; não vazio |
| acceptance_criteria | string[] | Sim | Critérios observáveis; não vazio |
| context_refs | objeto[] | Sim | ref, revision, purpose. Inclui finalidade `repositorio de origem` e outra referência com revisão `pendente` |
| constraints | string[] | Não | Limites da task |
| dependencies | string[] | Não | Tasks ou decisões prévias |
| repository_ref | string | Não | Workspace de execução nomeado na estratégia. O agente o grava em `tasks/<task_id>.yaml` |

Qualquer outro campo não listado invalida a task. A pessoa aprova com `/ai-supported-dev aprovar-plano`, que troca a revisão de `pendente` para `aprovada` no plano e nas tasks que o referenciam. Não copia a task nem preenche `repository_ref`.

READY_FOR_REVIEW exige `plan_ref`, ao menos uma decisão com evidência, ao menos uma task completa e `error_code` null. `blockers` pode listar tasks omitidas por questão aberta. A aprovação humana continua pendente. O validador não prova rastreabilidade nem suficiência dos critérios.

BLOCKED não traz tasks nem decisões e exige bloqueio e código. FAILED exige `DIRECTION_REQUIRED`, tasks vazias, decisões vazias e justificativa de impossibilidade de continuar. Use BLOCKED para lacuna que pode ser resolvida com complemento, correção, decisão ou liberação de acesso.

## Códigos e perguntas

| error_code | Informações necessárias |
| --- | --- |
| PLAN_CLARIFICATION_REQUIRED | Insumo e trecho, pergunta objetiva e impacto |
| TRADEOFF_DECISION_REQUIRED | Opções, consequências, recomendação e decisão solicitada |
| DIRECTION_REQUIRED | Sintoma, evidência, tentativas, impacto e direcionamento |

Para TRADEOFF_DECISION_REQUIRED, blockers inclui options (lista de strings com ao menos duas opções) e recommendation (string). owner recebe o papel nomeado no plano; se o plano não nomear, o responsável indicado pelo solicitante.

Exemplo de plano inteiro bloqueado:

```yaml
plan_id: PLAN-007
status: BLOCKED
summary: A especificação e o código divergem sobre a cardinalidade.
plan_ref: null
decisions: []
tasks: []
blockers:
- question: Um pedido possui uma ou várias unidades?
  impact: Sem a cardinalidade não há tasks de banco nem de API.
  evidence: spec.md#pedidos contradiz src/entities/order.js
  owner: Solicitante
error_code: PLAN_CLARIFICATION_REQUIRED
```

A comunicação ocorre pela saída e pelo contexto fornecido à sessão. O workflow de planejamento não cria transporte ou integração automática com outro agente.
