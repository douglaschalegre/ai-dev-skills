# Criar ambiente Docker

Leia [AI Supported Dev](../SKILL.md), selecione o workflow [workflow de docker](../references/docker/workflow.md) e adote-o para o pedido enviado nesta conversa. Resolva os links de referência a partir do arquivo que contém cada link.

Gere Dockerfile e docker-compose para testar a aplicação nova no workspace indicado. Se ela tiver frontend e backend, o Compose publica os dois; a porta do navegador é a do frontend. Informe a URL `http://localhost:<porta>` com essa porta do host. Se houver banco, a subida da API cria o banco se faltar e aplica só as migrations ainda não registradas. Se a porta 1433 já tiver SQL Server, não crie outro serviço. Não construa o repositório de origem. Não suba containers, não publique imagem e não altere o agente de implementação. Informe o comando `docker compose up` e avise que a linha do tempdb é a subida normal.
