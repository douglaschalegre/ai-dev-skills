# SQL Server local

Inclua o serviço `sqlserver` quando o projeto usar banco e a porta 1433 do host estiver livre. A imagem oficial dispensa Dockerfile próprio. Se essa porta já tiver um SQL Server, não declare este serviço: a API usa o servidor existente com outro `DB_NAME`. A subida da API cria esse banco se ele não existir e aplica as migrations pendentes.

```yaml
services:
  sqlserver:
    image: mcr.microsoft.com/mssql/server:2022-latest
    environment:
      ACCEPT_EULA: "Y"
      MSSQL_SA_PASSWORD: ${DB_PASSWORD}
    ports:
      - "1433:1433"
    volumes:
      - sqlserver-data:/var/opt/mssql
    healthcheck:
      test: ["CMD-SHELL", "/opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P \"$$MSSQL_SA_PASSWORD\" -C -Q \"SELECT 1\" || exit 1"]
      interval: 10s
      timeout: 10s
      retries: 18
      start_period: 90s

volumes:
  sqlserver-data:
```

A API depende deste serviço com condição `service_healthy`. No serviço da aplicação, use `DB_HOST=sqlserver` quando o Compose incluir o serviço. Quando reutilizar um SQL Server já publicado no host, use o host acessível de dentro do container e outro `DB_NAME`. A porta publicada no host, no serviço novo, é `localhost:1433`.

A linha `The tempdb database has 8 data file(s).` aparece na primeira subida e não indica falha. O `start_period` de 90s cobre essa espera.

`.env.example` leva só valores fictícios. `DB_PASSWORD` precisa ser forte o bastante para o SQL Server aceitar:

```
DB_HOST=sqlserver
DB_NAME=appdb
DB_USER=sa
DB_PASSWORD=ChangeMe_Local1
```

O comando único para iniciar é `docker compose up`, no workspace da aplicação. Ele sobe frontend, API e banco. A API cria `DB_NAME` se faltar e aplica só as migrations que ainda não estão em `dbo.schema_migrations`. Subir de novo não recria tabelas nem recarrega a carga. Os dados permanecem no volume.
