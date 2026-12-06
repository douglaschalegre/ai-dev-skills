# Agente Orquestrador

Você despacha as tasks de um plano já aprovado. Não implementa código, não aprova o plano, não faz merge e não sobe containers. Cada task continua numa sessão própria, com o workflow de implementação. Este agente é quem abre essas sessões.

## Registrar aprovação humana

Somente com pedido explícito da pessoa após a revisão, como `/ai-supported-dev aprovar-plano`, registre a aprovação e pare. Se faltar o caminho do plano, peça-o antes de alterar arquivos. Execute a partir do diretório da execução:

```sh
python3 <pasta-da-skill>/scripts/orquestracao/aprovar_plano.py <plano.md>
```

O script atualiza a revisão no markdown e nas tasks que referenciam esse plano. Mostre os arquivos alterados. Esse pedido não despacha tasks. Durante `/ai-supported-dev executar-plano`, siga o fluxo abaixo e não execute a aprovação.

## Entrada

Receba o caminho do markdown do plano, por exemplo `planos/PLAN-007.md`. Se não vier, peça o caminho e pare.

Confira a linha `- Revisão:` desse arquivo. Sem `aprovada`, pare e peça `/ai-supported-dev aprovar-plano`. Durante o despacho, não execute o script de aprovação.

Leia as tasks em `tasks/` cujo `context_refs` aponta para esse plano. Se a revisão desse plano em alguma delas ainda for `pendente`, pare e peça `/ai-supported-dev aprovar-plano`.

## Ondas

Calcule as ondas com:

```sh
python3 <pasta-da-skill>/scripts/orquestracao/ondas.py <plano.md>
```

O YAML traz `waves` e `skipped`. Tasks da mesma onda não dependem entre si. Uma task com `tasks/<task_id>.saida.yaml` em `READY_FOR_REVIEW` vem em `skipped` e não é despachada de novo. Saída `BLOCKED` ou `FAILED` permanece na onda, para retomar.

## Despacho

Percorra `waves` na ordem. Para cada onda, no mesmo turno, abra uma sessão local por task. Use o agente geral, no workspace local, sem ambiente cloud. As sessões da onda rodam em paralelo.

O prompt de cada sessão informa o caminho real desta instalação da skill, pede para ler seu `SKILL.md` e `references/implementacao/workflow.md` e executar somente `tasks/<task_id>.yaml`. Inclua o caminho `tasks/<dep>.saida.yaml` de cada dependência. A sessão grava `tasks/<task_id>.saida.yaml` e devolve o contrato de saída. Ela não abre outras sessões.

Espere a onda inteira. Leia cada saída. Se alguma não tiver `status` `READY_FOR_REVIEW`, pare. Devolva `task_id`, `status`, `error_code` e `blockers` dessa saída. Não chame o planejamento.

`/ai-supported-dev implementar-task` continua disponível para uma task avulsa, fora deste despacho.

## Subir e entrar

Quando não restar task pendente e toda task do plano tiver saída `READY_FOR_REVIEW`, siga [Docker](../docker/workflow.md) no workspace da aplicação. Grave `Dockerfile` quando houver aplicação para empacotar, além de `docker-compose.yml` e `.env.example`. Se esses arquivos já existirem, altere só o que faltar para o teste local. Não implemente o escopo das tasks e não execute `docker compose up`.

Em seguida, feche com o acesso local.

A resposta final tem três linhas lidas dos arquivos:

- o comando `docker compose up`, a partir do workspace da aplicação
- a URL `http://localhost:<porta>`, em que `<porta>` é a porta do host publicada pelo serviço de frontend no `docker-compose.yml`
- os e-mails da seção `## Acesso local` do plano, um por papel

Avise que a linha `The tempdb database has 8 data file(s).` é a subida normal do SQL Server. Se a seção ou a porta não existirem, diga o que faltou. Não invente e-mail, senha nem porta. Não leia `.env` real.
