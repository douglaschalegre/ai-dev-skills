"""Valida a estrutura mínima de um azure-pipelines.yaml de CI."""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _runtime import require_yaml  # noqa: E402

yaml = require_yaml()

USAGE = "Uso: python3 validate_pipeline.py <azure-pipelines.yaml>"
_TEST = re.compile(r"(^|[\s;&|])pytest\b|npm (?:run )?test\b", re.IGNORECASE)
_PUSH = re.compile(r"docker\s+push\b", re.IGNORECASE)
_BOOTSTRAP = re.compile(r"bootstrap_db\.py")
_SUDO_GPG = re.compile(r"sudo\s+gpg\b")
_ODBC = re.compile(r"msodbcsql18")
_DB_ENV = (
    "DB_HOST",
    "DB_PORT",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD",
    "DB_TRUST_SERVER_CERTIFICATE",
)
_WEB = ("AzureWebApp", "AzureRmWebApp")
_IMAGE_COMMANDS = {"push", "buildandpush"}


def _record(value) -> bool:
    return isinstance(value, dict)


def _jobs(data: dict) -> list[dict]:
    found: list[dict] = []

    def take(node) -> None:
        if not _record(node):
            return
        jobs = node.get("jobs")
        if isinstance(jobs, list):
            found.extend(job for job in jobs if _record(job))
        stages = node.get("stages")
        if isinstance(stages, list):
            for stage in stages:
                take(stage)

    take(data)
    return found


def _steps(node) -> list[dict]:
    found: list[dict] = []
    if _record(node):
        steps = node.get("steps")
        if isinstance(steps, list):
            found.extend(step for step in steps if _record(step))
        for key, value in node.items():
            if key != "steps":
                found.extend(_steps(value))
    elif isinstance(node, list):
        for item in node:
            found.extend(_steps(item))
    return found


def _text(value) -> str:
    return value if isinstance(value, str) else ""


def _task_name(step: dict) -> str:
    return _text(step.get("task"))


def _is_test(step: dict) -> bool:
    script = _text(step.get("script") or step.get("bash") or step.get("pwsh"))
    name = _text(step.get("displayName"))
    return bool(_TEST.search(script) or re.search(r"teste", name, re.IGNORECASE))


def _is_web_publish(step: dict) -> bool:
    name = _task_name(step)
    return name.startswith(_WEB)


def _is_image_push(step: dict) -> bool:
    name = _task_name(step)
    if name.startswith("Docker@"):
        inputs = step.get("inputs")
        command = ""
        if _record(inputs):
            command = _text(inputs.get("command"))
        if command.lower() in _IMAGE_COMMANDS:
            return True
    script = _text(step.get("script") or step.get("bash") or step.get("pwsh"))
    return bool(_PUSH.search(script))


def _script(step: dict) -> str:
    return _text(step.get("script") or step.get("bash") or step.get("pwsh"))


def _uses_sqlserver(job: dict) -> bool:
    services = job.get("services")
    return _record(services) and "sqlserver" in services


def _env(step: dict) -> dict:
    env = step.get("env")
    return env if _record(env) else {}


def _trust_yes(value) -> bool:
    return isinstance(value, str) and value.lower() == "yes"


def _sql_errors(jobs: list[dict]) -> list[str]:
    errors: list[str] = []
    sql_jobs = [job for job in jobs if _uses_sqlserver(job)]
    if not sql_jobs:
        return errors
    steps = [step for job in sql_jobs for step in _steps(job)]
    scripts = "\n".join(_script(step) for step in steps)
    if _BOOTSTRAP.search(scripts):
        errors.append(
            "passos: o pipeline não chama docker/bootstrap_db.py; o teste de schema cria o banco"
        )
    if _SUDO_GPG.search(scripts):
        errors.append("passos: gpg roda com --batch, sem sudo, porque o agente não tem TTY")
    if not _ODBC.search(scripts):
        errors.append("passos: instale msodbcsql18; o pip não traz o ODBC Driver 18")
    if "gpg" not in scripts or "--batch" not in scripts:
        errors.append("passos: a instalação do driver usa gpg --batch")
    test_envs = [_env(step) for step in steps if _is_test(step)]
    complete = [
        env
        for env in test_envs
        if all(key in env for key in _DB_ENV)
        and _trust_yes(env.get("DB_TRUST_SERVER_CERTIFICATE"))
    ]
    if not complete:
        errors.append(
            "passos: o teste com SQL Server define DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD e DB_TRUST_SERVER_CERTIFICATE=yes"
        )
    return errors


def _has_dispatch(data: dict) -> bool:
    pr = data.get("pr", None)
    trigger = data.get("trigger", None)
    if "pr" in data and pr not in (None, False, "none"):
        return True
    if "trigger" in data and trigger not in (None, False, "none"):
        return True
    return False


def validate(data) -> list[str]:
    errors: list[str] = []
    if not _record(data):
        return ["raiz: o documento precisa ser um mapa"]
    if not _has_dispatch(data):
        errors.append("disparo: informe trigger ou pr")
    jobs = _jobs(data)
    if any("deployment" in job for job in jobs):
        errors.append("jobs: job de deploy não entra neste pipeline")
    steps: list[dict] = []
    root_steps = data.get("steps")
    if isinstance(root_steps, list):
        steps.extend(step for step in root_steps if _record(step))
    for job in jobs:
        steps.extend(_steps(job))
    if not any(_is_test(step) for step in steps):
        errors.append("passos: inclua um passo de teste")
    if any(_is_web_publish(step) for step in steps):
        errors.append("steps: task de publicação web não entra neste pipeline")
    if any(_is_image_push(step) for step in steps):
        errors.append("steps: push de imagem não entra neste pipeline")
    errors.extend(_sql_errors(jobs))
    return errors


def _read_yaml(path: str):
    try:
        content = Path(path).read_text(encoding="utf-8")
    except OSError:
        raise RuntimeError("Não foi possível ler o arquivo informado.") from None
    try:
        return yaml.safe_load(content.removeprefix("\ufeff"))
    except yaml.YAMLError:
        raise RuntimeError("YAML inválido no arquivo informado.") from None


def main(args: list[str]) -> int:
    if len(args) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        data = _read_yaml(args[0])
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 2
    errors = validate(data)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Pipeline válido. Execução no Azure DevOps, aceite funcional e segredos não foram verificados.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
