"""Valida o contrato único de entrada e saída do agente de implementação."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _runtime import require_yaml  # noqa: E402

yaml = require_yaml()

CODES = (
    "PLAN_CLARIFICATION_REQUIRED",
    "TRADEOFF_DECISION_REQUIRED",
    "DIRECTION_REQUIRED",
)
STATUSES = ("READY_FOR_REVIEW", "BLOCKED", "FAILED")
RESULTS = ("PASS", "FAIL", "NOT_RUN")
_MISSING = object()
USAGE = (
    "Uso: python3 validate_contract.py input <task.yaml> | "
    "output <resultado.yaml> [--input <task.yaml>]"
)


def _nonempty(value) -> bool:
    return isinstance(value, str) and len(value.strip()) > 0


def _record(value) -> bool:
    return isinstance(value, dict)


class _Inspector:
    def __init__(self) -> None:
        self.errors: list[str] = []

    def expect(self, condition, path: str, rule: str) -> None:
        if not condition:
            self.errors.append(f"{path}: {rule}")

    def text(self, value, path: str) -> None:
        self.expect(_nonempty(value), path, "string não vazia obrigatória")

    def object(
        self,
        value,
        path: str,
        required: list[str],
        optional: list[str] | None = None,
    ) -> bool:
        if not _record(value):
            self.errors.append(f"{path}: objeto obrigatório")
            return False
        allowed = [*required, *(optional or [])]
        for key in required:
            self.expect(key in value, f"{path}.{key}", "campo obrigatório")
        for key in value:
            self.expect(key in allowed, path, "campo não previsto no contrato")
        return True

    def list(self, value, path: str, check, minimum: int = 0) -> None:
        if not isinstance(value, list):
            self.errors.append(f"{path}: lista obrigatória")
            return
        self.expect(len(value) >= minimum, path, f"lista com ao menos {minimum} item(ns)")
        for index, item in enumerate(value):
            check(item, f"{path}[{index}]")


def validate_input(data) -> list[str]:
    inspector = _Inspector()
    if not inspector.object(
        data,
        "input",
        [
            "task_id",
            "objective",
            "repository_ref",
            "scope",
            "acceptance_criteria",
            "context_refs",
        ],
        ["constraints", "dependencies"],
    ):
        return inspector.errors
    for key in ("task_id", "objective", "repository_ref"):
        inspector.text(data.get(key), f"input.{key}")
    for key in ("scope", "acceptance_criteria"):
        inspector.list(data.get(key), f"input.{key}", inspector.text, 1)

    def check_ref(item, path: str) -> None:
        if inspector.object(item, path, ["ref", "revision", "purpose"]):
            for key in ("ref", "revision", "purpose"):
                inspector.text(item.get(key), f"{path}.{key}")

    for key in ("constraints", "dependencies"):
        if key in data:
            inspector.list(data.get(key), f"input.{key}", inspector.text)
    inspector.list(data.get("context_refs"), "input.context_refs", check_ref, 1)
    return inspector.errors


def validate_output(output, task_input=_MISSING) -> list[str]:
    inspector = _Inspector()
    if not inspector.object(
        output,
        "output",
        [
            "task_id",
            "status",
            "summary",
            "implementation_ref",
            "changed_files",
            "artifacts",
            "validation",
            "blockers",
            "error_code",
        ],
    ):
        return inspector.errors
    inspector.expect(
        output.get("task_id") is None or _nonempty(output.get("task_id")),
        "output.task_id",
        "string ou null obrigatório",
    )
    if task_input is not _MISSING:
        raw_id = task_input.get("task_id") if _record(task_input) else None
        expected_id = raw_id if _nonempty(raw_id) else None
        inspector.expect(
            output.get("task_id") == expected_id,
            "output.task_id",
            "deve corresponder à entrada",
        )
    inspector.expect(output.get("status") in STATUSES, "output.status", "estado inválido")
    inspector.text(output.get("summary"), "output.summary")
    inspector.expect(
        output.get("implementation_ref") is None or _nonempty(output.get("implementation_ref")),
        "output.implementation_ref",
        "string ou null obrigatório",
    )
    inspector.list(output.get("changed_files"), "output.changed_files", inspector.text)

    def check_artifact(item, path: str) -> None:
        if inspector.object(item, path, ["path", "kind"]):
            inspector.text(item.get("path"), f"{path}.path")
            inspector.text(item.get("kind"), f"{path}.kind")

    inspector.list(output.get("artifacts"), "output.artifacts", check_artifact)

    def check_validation(item, path: str) -> None:
        if inspector.object(item, path, ["check", "result", "evidence"]):
            inspector.text(item.get("check"), f"{path}.check")
            inspector.expect(item.get("result") in RESULTS, f"{path}.result", "resultado inválido")
            inspector.text(item.get("evidence"), f"{path}.evidence")

    inspector.list(output.get("validation"), "output.validation", check_validation)

    def check_blocker(item, path: str) -> None:
        if inspector.object(
            item,
            path,
            ["question", "impact", "evidence", "owner"],
            ["options", "recommendation"],
        ):
            for key in ("question", "impact", "evidence", "owner"):
                inspector.text(item.get(key), f"{path}.{key}")
            if "options" in item:
                inspector.list(item.get("options"), f"{path}.options", inspector.text, 2)
            if "recommendation" in item:
                inspector.text(item.get("recommendation"), f"{path}.recommendation")
            if output.get("error_code") == "TRADEOFF_DECISION_REQUIRED":
                options = item.get("options")
                inspector.expect(
                    isinstance(options, list) and len(options) >= 2,
                    f"{path}.options",
                    "tradeoff exige opções",
                )
                inspector.text(item.get("recommendation"), f"{path}.recommendation")

    inspector.list(output.get("blockers"), "output.blockers", check_blocker)

    status = output.get("status")
    if status == "READY_FOR_REVIEW":
        inspector.text(output.get("task_id"), "output.task_id")
        inspector.text(output.get("implementation_ref"), "output.implementation_ref")
        inspector.expect(
            output.get("error_code") is None,
            "output.error_code",
            "deve ser null quando pronta",
        )
        blockers = output.get("blockers")
        inspector.expect(
            isinstance(blockers, list) and len(blockers) == 0,
            "output.blockers",
            "deve estar vazio quando pronta",
        )
        validation = output.get("validation")
        inspector.expect(
            isinstance(validation, list)
            and any(isinstance(item, dict) and item.get("result") == "PASS" for item in validation),
            "output.validation",
            "entrega pronta exige validação PASS",
        )
        inspector.expect(
            not isinstance(validation, list)
            or not any(isinstance(item, dict) and item.get("result") == "FAIL" for item in validation),
            "output.validation",
            "entrega pronta não pode conter FAIL",
        )
    elif status in ("BLOCKED", "FAILED"):
        inspector.expect(
            output.get("error_code") in CODES,
            "output.error_code",
            "código obrigatório para bloqueio/falha",
        )
        blockers = output.get("blockers")
        inspector.expect(
            isinstance(blockers, list) and len(blockers) > 0,
            "output.blockers",
            "motivo obrigatório para bloqueio/falha",
        )
        if status == "FAILED":
            inspector.expect(
                output.get("error_code") == "DIRECTION_REQUIRED",
                "output.error_code",
                "FAILED exige DIRECTION_REQUIRED",
            )
    return inspector.errors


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
    kind = args[0] if args else None
    file = args[1] if len(args) > 1 else None
    flag = args[2] if len(args) > 2 else None
    input_file = args[3] if len(args) > 3 else None
    extra = args[4:]
    if kind == "input":
        mode_ok = flag is None and input_file is None
    else:
        mode_ok = (flag is None and input_file is None) or (
            flag == "--input" and input_file is not None
        )
    if kind not in ("input", "output") or not file or extra or not mode_ok:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        data = _read_yaml(file)
        task_input = _read_yaml(input_file) if input_file else _MISSING
        errors = validate_input(data) if kind == "input" else validate_output(data, task_input)
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 2
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Contrato válido. Aceite funcional e permissões não foram verificados.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
