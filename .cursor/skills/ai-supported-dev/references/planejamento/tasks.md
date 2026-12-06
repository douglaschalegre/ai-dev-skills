# break_into_tasks

Quebre somente a estratégia já rastreada. Cada task cabe em uma capacidade do executor:

- `implement_sql_server`: schema, relações, constraints e migrations para SQL Server
- `implement_api`: API Python 3/FastAPI, regras, autorização e adaptador de SDK
- `integrate_sso`: SSO iDigital, somente com contrato oficial nos insumos
- `apply_design_system`: identidade SENAI, quando a interface estiver no escopo e os materiais existirem
- `configure_azure_pipeline`: `azure-pipelines.yaml` na raiz do workspace, a partir do template da skill

Mantenha a linguagem do frontend da origem no adaptador e em `apply_design_system`. Não crie task para trocá-la. Não crie task de observabilidade sem decisão humana. Não crie task de Dockerfile, Compose, Nginx ou infraestrutura. A orquestração grava Dockerfile, Compose e `.env.example` ao fechar o plano. A omissão dessas tasks não omite a interface: o adaptador e `apply_design_system` gravam a interface na aplicação nova, no mesmo workspace da API. O repositório de origem não recebe a interface e não é construído pelo Compose.

Em todo plano `READY_FOR_REVIEW`, inclua uma task `configure_azure_pipeline` por último. `dependencies` lista todas as outras tasks emitidas. O objetivo é gravar `azure-pipelines.yaml` na raiz do workspace de execução. O escopo é esse arquivo. Os critérios observáveis são:

- o arquivo existe na raiz do workspace e `scripts/implementacao/validate_pipeline.py` o aceita
- há um passo que executa os testes do projeto, por padrão `python -m pytest`
- quando o plano tem task de banco, o job declara o service container do SQL Server, instala o ODBC Driver 18 com `gpg --batch` (sem `sudo gpg`), espera a porta `1433` e o teste recebe `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` e `DB_TRUST_SERVER_CERTIFICATE`
- o pipeline não chama `docker/bootstrap_db.py` nem outro arquivo gravado só no fechamento do plano; o teste de schema cria o banco quando `DB_HOST` existe
- quando o workspace tem script de teste de frontend, um job executa esse script
- a senha do banco de CI é o valor fictício da variável `SQL_SA_PASSWORD` do template, sem valor lido de `.env`

Quando a origem tem SDK proprietário, inclua uma task `implement_api` cujo objetivo é o adaptador que preserva a assinatura original.

A task leva `repository_ref` igual ao workspace de execução nomeado na estratégia. `context_refs` inclui:

- o repositório de origem, com finalidade `repositorio de origem`
- o plano, com revisão `pendente`

`acceptance_criteria` é observável e não vazio. `dependencies` seguem a ordem da estratégia. O nome da capacidade do executor fica no plano, não como campo extra da task.

Quando o levantamento tem telas, o critério da interface cita cada uma e o que cada papel vê. A carga cria um usuário fixture por papel, com o e-mail sintético da seção Acesso local. Fluxo de autenticação omitido (Google, OTP, envio de e-mail) entra como critério negativo: essas telas não existem. Sem serviço de e-mail, a interface não promete mensagem. A task `apply_design_system` depende das tasks de interface que materializam as telas que ela cobre, e exige card, modal, tabela e filtro com superfície nos dois temas. Cor de acento, como teal e navy do relatório, não congela o fundo do card. Sem essa conferência, a quebra não emite `READY_FOR_REVIEW`.

Grave o plano fora do repositório de origem, em `planos/<plan_id>.md`, com revisão pendente. Grave cada task em `tasks/<task_id>.yaml`, com `repository_ref` do workspace e revisão `pendente`. A pessoa aprova com `/ai-supported-dev aprovar-plano`, que troca a revisão do plano e das tasks que o referenciam. Use este modelo:

```markdown
# Plano <plan_id>

- Objetivo: <objective>
- Repositório de origem: <repository_ref>
- Revisão: pendente

## Levantamento
### <dimensão>
- Achado: <fato>. Evidência: <caminho ou seção>

## Gaps
| Item | Classe | Evidência |
| --- | --- | --- |
| <item> | migração direta, decisão necessária ou fora de escopo | <referência> |

## Estratégia
1. <decisão>. Evidência: <referência>. Capacidade: <uma das capacidades do executor, ou nenhuma se ficar no levantamento>

## Tasks
### <task_id> — <capacidade do executor>
- Objetivo, escopo, critérios, dependências, repository_ref do workspace e referências

## Acesso local
- Papel <papel>: <e-mail sintético>

## Omissões
- <task não emitida, pergunta, impacto, evidência e responsável>
```

`## Acesso local` lista um e-mail sintético por papel, sem senha e sem dado pessoal. A task de carga usa esses e-mails.

Tasks dependentes de questão aberta entram em Omissões e em `blockers`, não em `tasks`. A quebra fica incompleta se uma task emitida não tiver critério observável ou referência de origem e plano.
