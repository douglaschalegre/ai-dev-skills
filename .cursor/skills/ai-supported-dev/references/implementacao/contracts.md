# Contrato único

Os campos correspondem às seções 6.1–6.3 do TDD. A mesma estrutura vale para toda capacidade. Os tipos internos de listas foram concretizados para permitir validação automática.

## Entrada

| Campo | Tipo | Obrigatório | Regra |
| --- | --- | --- | --- |
| task_id | string | Sim | Identificador estável, não vazio |
| objective | string | Sim | Entrega verificável |
| repository_ref | string | Sim | Workspace de execução nomeado no plano e gravado em `tasks/<task_id>.yaml`; esclarecer se ambíguo |
| scope | string[] | Sim | Componentes/alterações autorizados; não vazio |
| acceptance_criteria | string[] | Sim | Critérios observáveis, não vazio |
| context_refs | objeto[] | Sim | Cada item: ref, revision, purpose; incluir plano aprovado |
| constraints | string[] | Não | Restrições de implementação e acesso |
| dependencies | string[] | Não | Tasks/decisões prévias |

O planejamento produz o conteúdo, o `repository_ref` e as referências. A pessoa aprova o plano com `/ai-supported-dev aprovar-plano`. O despacho em ondas usa `/ai-supported-dev executar-plano`; uma task avulsa continua em `/ai-supported-dev implementar-task`. O validador não verifica a existência, a aprovação ou a revisão de um documento, nem o acesso ao repositório. O agente confere esses insumos antes de executar a parte dependente. Plano sem revisão aprovada pede esclarecimento com PLAN_CLARIFICATION_REQUIRED.

## Saída

Todos os campos abaixo são obrigatórios, inclusive listas vazias e valores null.

| Campo | Tipo | Regra |
| --- | --- | --- |
| task_id | string/null | Mesmo ID da entrada; null somente se não pôde ser lido |
| status | string | READY_FOR_REVIEW, BLOCKED ou FAILED |
| summary | string | Resultado objetivo |
| implementation_ref | string/null | Caminho do workspace + branch/commit ou diff inspecionável; null se não houve alteração |
| changed_files | string[] | Somente arquivos efetivamente alterados nesta task |
| artifacts | objeto[] | Cada item: path e kind; lista vazia quando não há artefatos |
| validation | objeto[] | Cada item: check, result e evidence |
| blockers | objeto[] | Cada item: question, impact, evidence e owner |
| error_code | string/null | Um dos três códigos de bloqueio, ou null quando pronta |

result usa PASS, FAIL ou NOT_RUN. evidence registra comando/resultado observável ou motivo de não execução; nunca fabrique aprovação. NOT_RUN para validação necessária exige bloqueio. Uma verificação opcional não executada pode ser registrada, com sua limitação explícita.

READY_FOR_REVIEW exige task_id e implementation_ref preenchidos, blockers vazio, error_code null e validação com ao menos um PASS e nenhum FAIL. O agente também precisa conferir os critérios funcionais da task; esses fatos não são comprovados pelo validador.

BLOCKED exige bloqueador e código coerentes. FAILED exige DIRECTION_REQUIRED e justificativa de impossibilidade de continuar. Use BLOCKED para uma situação que pode ser resolvida com esclarecimento, decisão ou liberação.

## Códigos e perguntas

| error_code | Informações necessárias |
| --- | --- |
| PLAN_CLARIFICATION_REQUIRED | Dúvida objetiva, referência/trecho e efeito sobre a task |
| TRADEOFF_DECISION_REQUIRED | Opções e consequências; recomendação técnica e pergunta de decisão |
| DIRECTION_REQUIRED | Sintoma, evidência, tentativas e direcionamento solicitado |

Para TRADEOFF_DECISION_REQUIRED, blockers inclui options (lista de strings com ao menos duas opções) e recommendation (string). owner recebe o papel nomeado no plano; se o plano não nomear, o responsável indicado pelo solicitante.

Exemplo de retorno sem alteração:

```yaml
task_id: IMP-042
status: BLOCKED
summary: Falta definir o comportamento solicitado.
implementation_ref: null
changed_files: []
artifacts: []
validation: []
blockers:
- question: Qual resposta deve ser retornada quando o recurso não existir?
  impact: Não é possível implementar o endpoint sem escolher um comportamento.
  evidence: A referência da task não define esse caso.
  owner: Planejamento
error_code: PLAN_CLARIFICATION_REQUIRED
```

Retome com o mesmo task_id e uma entrada atualizada contendo a decisão. Grave a saída em `tasks/<task_id>.saida.yaml`. A sessão seguinte lê esse arquivo. O workflow de implementação não invoca outro agente.
