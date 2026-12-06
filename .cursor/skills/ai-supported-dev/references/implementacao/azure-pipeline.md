# configure_azure_pipeline

Grave `azure-pipelines.yaml` na raiz do workspace nomeado em `repository_ref`. O modelo está em [azure-pipelines.yaml](azure-pipelines.yaml), ao lado desta referência. Ele cobre o caso deste marco: Python, pytest e SQL Server. Ajuste o arquivo ao projeto. Grave só esse arquivo.

O pipeline da origem fica de fora. A origem pode ser outra stack. Não opere o Azure DevOps, não abra pull request, não faça merge e não implante. Executar o pipeline no Azure DevOps não é verificação desta task.

## O que ajustar

Leia a versão de Python do projeto (`.python-version`, `requires-python` ou o runtime já usado). Se o projeto não fixar versão, mantenha `3.12`.

Instale pelo arquivo que o workspace já usa. Com `requirements.txt`, use `python -m pip install -r requirements.txt`. Sem esse arquivo e com `pyproject.toml`, use `python -m pip install .`. Sem os dois, devolva `PLAN_CLARIFICATION_REQUIRED`.

O passo de teste padrão é `python -m pytest --junitxml=$(Build.ArtifactStagingDirectory)/pytest.xml`. Se o projeto já definir outro comando de teste, use esse comando e publique JUnit quando a ferramenta gerar esse formato.

Quando o plano tiver task de banco, copie o job do template com o service container `sqlserver`, a instalação do ODBC Driver 18, a espera da porta `1433` e o pytest com `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` e `DB_TRUST_SERVER_CERTIFICATE=yes`. O `ubuntu-latest` não tem esse driver: `pip install pyodbc` não basta. O passo do driver usa `gpg --dearmor --batch --yes` e só então `sudo install`. `sudo gpg` falha porque o agente não tem TTY. Sem task de banco, retire o serviço, o driver, a espera e essas variáveis. A senha permanece a variável `SQL_SA_PASSWORD` com o valor fictício `Ci_Test_Pass1` do template. Esse valor serve só ao container efêmero do job. Não leia `.env` real, não copie senha, token ou dado pessoal.

Não chame `docker/bootstrap_db.py` nem outro arquivo que a orquestração só grava ao fechar o plano. O teste de schema, escrito na task de banco, cria `DB_NAME` quando `DB_HOST` existe e aplica as migrations. O pipeline não cria o banco.

Acrescente um job de frontend somente quando o workspace tiver script de teste de verdade. O placeholder do npm (`echo "Error: no test specified" && exit 1`) não conta. Use a versão de Node do projeto, ou `20.x` se ele não fixar, e o instalador do lockfile. Exemplo:

```yaml
- job: frontend
  steps:
    - checkout: self
    - task: NodeTool@0
      inputs:
        versionSpec: "20.x"
    - script: npm ci
      displayName: Instalar dependências do frontend
    - script: npm test
      displayName: Testes do frontend
```

Lint ou typecheck entram só quando o projeto já configura o comando, como `ruff` ou `mypy`. Não introduza ferramenta nova.

Se `azure-pipelines.yaml` já existir, altere só o que faltar para os critérios.

## Validação

Confira a estrutura com:

```sh
python3 <pasta-da-skill>/scripts/implementacao/validate_pipeline.py <workspace>/azure-pipelines.yaml
```

Registre o comando e o resultado real em `validation`. Falha do validador impede `READY_FOR_REVIEW`. A execução no Azure DevOps é verificação opcional e fica `NOT_RUN`, com essa limitação explícita. O validador não prova que o pipeline rodou na plataforma.
