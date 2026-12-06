# Executar plano

Leia [AI Supported Dev](../SKILL.md), selecione o workflow [workflow de orquestracao](../references/orquestracao/workflow.md) e adote-o para o plano indicado nesta conversa. Resolva os links de referência a partir do arquivo que contém cada link.

Despache as tasks aprovadas em ondas. Cada task roda numa sessão local própria, com o workflow interno de implementação, e grava `tasks/<task_id>.saida.yaml`. Não aprove o plano, não implemente você mesmo o escopo das tasks e não suba containers.

Com todas as tasks em `READY_FOR_REVIEW`, grave `Dockerfile` quando houver aplicação para empacotar, além de `docker-compose.yml` e `.env.example`, no workspace da aplicação. Arquivo que já existir é ajustado só no que faltar para o teste local.

Ao terminar, informe `docker compose up`, a URL do frontend e os e-mails de fixture da seção Acesso local do plano.
