import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

from validate_pipeline import validate, yaml  # noqa: E402

TEMPLATE = SCRIPTS.parents[1] / "references" / "implementacao" / "azure-pipelines.yaml"


def load(text: str):
    return yaml.safe_load(text)


class ValidatePipelineTest(unittest.TestCase):
    def test_template_e_valido(self):
        data = yaml.safe_load(TEMPLATE.read_text(encoding="utf-8"))
        self.assertEqual(validate(data), [])

    def test_pytest_sem_banco_e_valido(self):
        data = load(
            """
            trigger:
              - main
            jobs:
              - job: backend
                steps:
                  - script: python -m pytest
            """
        )
        self.assertEqual(validate(data), [])

    def test_sem_disparo(self):
        data = load(
            """
            jobs:
              - job: backend
                steps:
                  - script: python -m pytest
            """
        )
        self.assertIn("disparo: informe trigger ou pr", validate(data))

    def test_sem_passo_de_teste(self):
        data = load(
            """
            pr:
              branches:
                include: [main]
            jobs:
              - job: backend
                steps:
                  - script: python -m pip install -r requirements.txt
            """
        )
        self.assertIn("passos: inclua um passo de teste", validate(data))

    def test_job_de_deploy(self):
        data = load(
            """
            trigger:
              branches:
                include: [main]
            jobs:
              - deployment: producao
                environment: prod
                strategy:
                  runOnce:
                    deploy:
                      steps:
                        - script: python -m pytest
            """
        )
        self.assertIn("jobs: job de deploy não entra neste pipeline", validate(data))

    def test_publicacao_web(self):
        data = load(
            """
            pr:
              branches:
                include: [main]
            jobs:
              - job: backend
                steps:
                  - script: python -m pytest
                  - task: AzureWebApp@1
                    inputs:
                      appName: app
            """
        )
        self.assertIn(
            "steps: task de publicação web não entra neste pipeline",
            validate(data),
        )

    def test_sqlserver_sem_driver_falha(self):
        data = load(
            """
            trigger:
              - main
            jobs:
              - job: backend
                services:
                  sqlserver:
                    image: mcr.microsoft.com/mssql/server:2022-latest
                steps:
                  - script: python -m pytest
                    displayName: Testes
                    env:
                      DB_HOST: 127.0.0.1
                      DB_PORT: "1433"
                      DB_NAME: ci
                      DB_USER: sa
                      DB_PASSWORD: $(SQL_SA_PASSWORD)
                      DB_TRUST_SERVER_CERTIFICATE: "yes"
            """
        )
        errors = validate(data)
        self.assertIn(
            "passos: instale msodbcsql18; o pip não traz o ODBC Driver 18",
            errors,
        )

    def test_sudo_gpg_e_bootstrap_falham(self):
        data = load(
            """
            trigger:
              - main
            jobs:
              - job: backend
                services:
                  sqlserver:
                    image: mcr.microsoft.com/mssql/server:2022-latest
                steps:
                  - script: sudo gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg
                  - script: sudo ACCEPT_EULA=Y apt-get install -y msodbcsql18
                  - script: python docker/bootstrap_db.py
                  - script: python -m pytest
                    displayName: Testes
                    env:
                      DB_HOST: 127.0.0.1
                      DB_PORT: "1433"
                      DB_NAME: ci
                      DB_USER: sa
                      DB_PASSWORD: $(SQL_SA_PASSWORD)
                      DB_TRUST_SERVER_CERTIFICATE: "yes"
            """
        )
        errors = validate(data)
        self.assertIn(
            "passos: o pipeline não chama docker/bootstrap_db.py; o teste de schema cria o banco",
            errors,
        )
        self.assertIn(
            "passos: gpg roda com --batch, sem sudo, porque o agente não tem TTY",
            errors,
        )

    def test_teste_sql_sem_trust_falha(self):
        data = load(
            """
            trigger:
              - main
            jobs:
              - job: backend
                services:
                  sqlserver:
                    image: mcr.microsoft.com/mssql/server:2022-latest
                steps:
                  - script: gpg --dearmor --batch --yes && apt-get install -y msodbcsql18
                  - script: python -m pytest
                    env:
                      DB_HOST: 127.0.0.1
                      DB_PORT: "1433"
                      DB_NAME: ci
                      DB_USER: sa
                      DB_PASSWORD: $(SQL_SA_PASSWORD)
            """
        )
        self.assertIn(
            "passos: o teste com SQL Server define DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD e DB_TRUST_SERVER_CERTIFICATE=yes",
            validate(data),
        )

    def test_push_de_imagem(self):
        data = load(
            """
            trigger:
              branches:
                include: [main]
            jobs:
              - job: backend
                steps:
                  - script: python -m pytest
                  - task: Docker@2
                    inputs:
                      command: push
                      repository: app
            """
        )
        self.assertIn("steps: push de imagem não entra neste pipeline", validate(data))

    def test_cli_aceita_template_e_rejeita_yaml_invalido(self):
        script = SCRIPTS / "validate_pipeline.py"
        accepted = subprocess.run(
            [sys.executable, str(script), str(TEMPLATE)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(accepted.returncode, 0)
        self.assertNotIn("Ci_Test_Pass1", accepted.stdout)
        with tempfile.TemporaryDirectory(prefix="pipeline-") as directory:
            path = Path(directory) / "azure-pipelines.yaml"
            path.write_text("trigger: [NAO_IMPRIMIR\n", encoding="utf-8")
            rejected = subprocess.run(
                [sys.executable, str(script), str(path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(rejected.returncode, 2)
            self.assertNotIn("NAO_IMPRIMIR", rejected.stderr)
            self.assertEqual(
                subprocess.run(
                    [sys.executable, str(script)],
                    capture_output=True,
                    text=True,
                    check=False,
                ).returncode,
                2,
            )


if __name__ == "__main__":
    unittest.main()
