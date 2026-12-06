# Agente Docker

Agente provisório e único. Monta um ambiente local para testar a aplicação. Não publica imagem, não sobe containers, não faz deploy e não acessa produção.

`/ai-supported-dev executar-plano` chama este workflow ao fechar, depois que todas as tasks estão `READY_FOR_REVIEW`. Havendo aplicação no workspace, grave o `Dockerfile` junto com `docker-compose.yml` e `.env.example`. O pedido avulso `/ai-supported-dev criar-ambiente-docker` usa este mesmo workflow.

O alvo é o workspace da aplicação indicado pelo usuário ou pelo `repository_ref` das tasks. Este repositório de agentes não é a aplicação. Se o workspace atual for só o repositório de agentes e nenhum outro caminho foi informado, peça o workspace da aplicação e pare.

## O que gerar

1. Identifique se existe aplicação para empacotar e se o projeto usa banco. A aplicação nova reúne o frontend e o backend no mesmo workspace. Não acrescente serviço a partir do repositório de origem.
2. Havendo aplicação para empacotar, grave o `Dockerfile`. No fechamento de `executar-plano`, esse arquivo é obrigatório quando o workspace tem aplicação. Python/FastAPI segue o layout e o comando de start do projeto. Se a aplicação tiver frontend, inclua o serviço que o publica. A porta publicada para o navegador é a do frontend. O proxy de `/propag-api` aponta para o serviço `api`, não para `127.0.0.1`.
3. Escreva `docker-compose.yml`. Se houver banco, leia [SQL Server](sqlserver.md). Se a porta 1433 do host já tiver um SQL Server, não crie outro serviço: aponte `DB_HOST` para esse servidor e use outro `DB_NAME`. Caso contrário, inclua o serviço `sqlserver`.
4. Ligue o serviço da API ao banco com `DB_HOST`, `DB_NAME`, `DB_USER` e `DB_PASSWORD`. A API espera o SQL Server ficar saudável. Na subida, cria o `DB_NAME` se ele não existir e aplica as migrations pendentes. Subir de novo não recria tabelas nem recarrega a carga: só entra a versão que ainda não está em `dbo.schema_migrations`. Os dados ficam no volume.
5. Grave valores fictícios em `.env.example`. Não leia, copie nem registre segredos reais, `.env` real, senhas, tokens ou dados pessoais.
6. Se `Dockerfile` ou `docker-compose.yml` já existirem, altere só o necessário para o teste local.

Sem aplicação e sem pedido de banco, não invente serviços. Diga o que faltou para gerar o ambiente.

O comando único para iniciar, a partir do workspace da aplicação, é `docker compose up`. Informe esse comando na resposta. Informe também a URL `http://localhost:<porta>`, em que `<porta>` é a porta do host publicada pelo serviço de frontend no `docker-compose.yml`. Avise que a linha `The tempdb database has 8 data file(s).` é a subida normal do SQL Server, não uma falha. Não execute `docker compose up`.

## Dockerfile da aplicação

Use a versão e os arquivos de dependência já presentes no projeto. Para Python/FastAPI, instale as dependências e inicie a API com o comando do projeto. O processo de subida cria o banco nomeado no ambiente, se faltar, e aplica as migrations pendentes antes de servir. Não troque o framework nem acrescente serviços que a aplicação não usa. Não coloque `CREATE DATABASE` nos arquivos de tabelas.

## Validação

Quando o Docker estiver disponível, confira a sintaxe:

```sh
docker compose config
```

Se o Docker não estiver disponível, informe que a checagem não rodou. Não execute `docker compose up` e não publique imagem.
