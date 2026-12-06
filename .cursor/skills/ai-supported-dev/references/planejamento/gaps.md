# analyze_gaps

Compare o levantamento com o alvo deste marco. O banco alvo é SQL Server. A stack é Python 3, FastAPI e SQL Server com migrações. Não proponha outra stack.

Classifique cada item do levantamento:

- migração direta: o comportamento do código da origem cabe numa task do executor sem decisão nova, mesmo quando a especificação ou o histórico divergem
- decisão necessária: nem o código nem o contexto definem o comportamento, ou há mais de uma alternativa válida
- fora de escopo: não pertence a esta migração, inclusive Nginx, Terraform, manifests, deploy e auditoria geral da origem. Essa classe não deixa a interface no repositório de origem: a aplicação nova reúne a interface e a API no mesmo workspace.

O pipeline de CI é migração direta. A evidência é o template `references/implementacao/azure-pipelines.yaml`. A task `configure_azure_pipeline` grava esse arquivo no workspace. Dockerfile e Compose não viram task: a orquestração os grava no fechamento. O pipeline da origem não é copiado.

Cubra as dimensões de migração: banco de dados, backend, segurança e autenticação, integração e linguagem do frontend, regras de negócio e observabilidade.

A linguagem do frontend da origem é migração direta e é mantida. Não abra decisão nem bloqueio para trocá-la, e não crie task de troca. Observabilidade permanece no levantamento e só vira task depois de decisão humana registrada nos insumos.

SDK proprietário na origem é gap de integração: a estratégia precisa do adaptador que preserva a assinatura original. Ausência de contrato SSO iDigital é decisão necessária e bloqueia somente a task de SSO.

Uma dimensão sem classificação deixa a análise incompleta. Não converta decisão necessária em migração direta por suposição.
