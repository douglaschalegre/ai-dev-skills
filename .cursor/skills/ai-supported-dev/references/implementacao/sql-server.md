# implement_sql_server

Use o modelo de dados, cardinalidades, regras, versão do SQL Server e convenções de migration fornecidos na task. Se faltar uma definição necessária, devolva PLAN_CLARIFICATION_REQUIRED. Não derive uma relação ambígua ou regra de unicidade apenas do frontend.

Implemente somente tabelas/colunas/relações/índices previstos, com tipos e constraints adequados ao contrato. Use o mecanismo de migrations já existente. Reexecutar o runner deve respeitar o histórico das migrations aplicadas; não invente uma exigência de repetir scripts destrutivos.

Execute migrations e fixtures apenas no banco isolado identificado e autorizado pelo ambiente. A pessoa não cria o banco nem aplica script. A task escreve migrations idempotentes: cada arquivo grava a versão em `dbo.schema_migrations` e não refaz tabelas nem carga se essa versão já existe. O arquivo `.sql` não contém `CREATE DATABASE` nem os nomes `master`, `model`, `msdb` ou `tempdb`. Quem sobe a aplicação cria o `DB_NAME` se ele não existir e aplica só as versões pendentes. Senha, token e `.env` real não entram no chat nem nos logs.

O smoke que roda quando `DB_HOST` existe cria `DB_NAME` em Python antes de aplicar as migrations, conectando em `master` só nesse helper. A conexão usa `ODBC Driver 18 for SQL Server`, `Encrypt=yes` e `TrustServerCertificate` lido de `DB_TRUST_SERVER_CERTIFICATE` (padrão `yes`). O pipeline de CI não cria o banco e não chama script de Docker. O teste aplica as migrations duas vezes e confere que a carga não duplicou. Em Python 3.12, instante UTC usa `datetime.now(UTC)`. `datetime.utcnow()` não entra no código.

Use scripts/CLI existentes como sql_test_runner quando disponíveis. Se a verificação precisar do servidor e ele não responder, devolva `DIRECTION_REQUIRED` com o comando único que sobe a aplicação, `docker compose up`, sem colar segredo. Não tente acessar produção, não execute `docker compose up` e não crie infraestrutura.

Valide os casos afetados: aplicação da migration, integridade das relações, valores inválidos e unicidade conforme os critérios. Carga/transformação de dados só ocorre se houver task explícita com mapeamento e critérios de conferência aprovados.

Entregue scripts alterados em artifacts e resultados reais em validation pelo contrato comum.
