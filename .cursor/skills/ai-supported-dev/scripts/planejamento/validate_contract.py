"""Valida o contrato único de entrada e saída do agente de planejamento."""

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
FEEDBACK_CODES = (
    "PLAN_CLARIFICATION_REQUIRED",
    "TRADEOFF_DECISION_REQUIRED",
)
STATUSES = ("READY_FOR_REVIEW", "BLOCKED", "FAILED")
ORIGIN_PURPOSE = "repositorio de origem"
PENDING_REVISION = "pendente"
_MISSING = object()
USAGE = (
    "Uso: python3 validate_contract.py input <pedido.yaml> | "
    "output <resultado.yaml> [--input <pedido.yaml>]"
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


def _check_blocker(inspector: _Inspector, item, path: str, error_code) -> None:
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
        if error_code == "TRADEOFF_DECISION_REQUIRED":
            options = item.get("options")
            inspector.expect(
                isinstance(options, list) and len(options) >= 2,
                f"{path}.options",
                "tradeoff exige opções",
            )
            inspector.text(item.get("recommendation"), f"{path}.recommendation")


def _check_ref(inspector: _Inspector, item, path: str) -> None:
    if inspector.object(item, path, ["ref", "revision", "purpose"]):
        for key in ("ref", "revision", "purpose"):
            inspector.text(item.get(key), f"{path}.{key}")


def _check_task(inspector: _Inspector, item, path: str) -> None:
    if not inspector.object(
        item,
        path,
        ["task_id", "objective", "scope", "acceptance_criteria", "context_refs"],
        ["constraints", "dependencies", "repository_ref"],
    ):
        return
    for key in ("task_id", "objective"):
        inspector.text(item.get(key), f"{path}.{key}")
    if "repository_ref" in item:
        inspector.text(item.get("repository_ref"), f"{path}.repository_ref")
    for key in ("scope", "acceptance_criteria"):
        inspector.list(item.get(key), f"{path}.{key}", inspector.text, 1)
    for key in ("constraints", "dependencies"):
        if key in item:
            inspector.list(item.get(key), f"{path}.{key}", inspector.text)
    inspector.list(
        item.get("context_refs"),
        f"{path}.context_refs",
        lambda ref, ref_path: _check_ref(inspector, ref, ref_path),
        1,
    )
    refs = item.get("context_refs")
    if isinstance(refs, list):
        origin = [
            index
            for index, ref in enumerate(refs)
            if _record(ref) and ref.get("purpose") == ORIGIN_PURPOSE
        ]
        pending = [
            index
            for index, ref in enumerate(refs)
            if _record(ref) and ref.get("revision") == PENDING_REVISION
        ]
        inspector.expect(
            any(left != right for left in origin for right in pending),
            f"{path}.context_refs",
            "exige repositório de origem e outra referência com revisão pendente",
        )


def validate_input(data) -> list[str]:
    inspector = _Inspector()
    if not inspector.object(
        data,
        "input",
        ["plan_id", "objective", "repository_ref", "source_refs"],
        ["constraints", "execution_feedback"],
    ):
        return inspector.errors
    for key in ("plan_id", "objective", "repository_ref"):
        inspector.text(data.get(key), f"input.{key}")
    inspector.list(
        data.get("source_refs"),
        "input.source_refs",
        lambda item, path: _check_ref(inspector, item, path),
        1,
    )
    if "constraints" in data:
        inspector.list(data.get("constraints"), "input.constraints", inspector.text)

    def check_feedback(item, path: str) -> None:
        if not inspector.object(item, path, ["task_id", "error_code", "blockers"]):
            return
        inspector.text(item.get("task_id"), f"{path}.task_id")
        code = item.get("error_code")
        inspector.expect(code in FEEDBACK_CODES, f"{path}.error_code", "código de retomada inválido")
        inspector.list(
            item.get("blockers"),
            f"{path}.blockers",
            lambda blocker, blocker_path: _check_blocker(inspector, blocker, blocker_path, code),
        )

    if "execution_feedback" in data:
        check_feedback(data.get("execution_feedback"), "input.execution_feedback")
    return inspector.errors


def validate_output(output, plan_input=_MISSING) -> list[str]:
    inspector = _Inspector()
    if not inspector.object(
        output,
        "output",
        [
            "plan_id",
            "status",
            "summary",
            "plan_ref",
            "decisions",
            "tasks",
            "blockers",
            "error_code",
        ],
    ):
        return inspector.errors
    inspector.expect(
        output.get("plan_id") is None or _nonempty(output.get("plan_id")),
        "output.plan_id",
        "string ou null obrigatório",
    )
    if plan_input is not _MISSING:
        raw_id = plan_input.get("plan_id") if _record(plan_input) else None
        expected_id = raw_id if _nonempty(raw_id) else None
        inspector.expect(
            output.get("plan_id") == expected_id,
            "output.plan_id",
            "deve corresponder à entrada",
        )
    inspector.expect(output.get("status") in STATUSES, "output.status", "estado inválido")
    inspector.text(output.get("summary"), "output.summary")
    inspector.expect(
        output.get("plan_ref") is None or _nonempty(output.get("plan_ref")),
        "output.plan_ref",
        "string ou null obrigatório",
    )

    def check_decision(item, path: str) -> None:
        if inspector.object(item, path, ["decision", "evidence"]):
            inspector.text(item.get("decision"), f"{path}.decision")
            inspector.text(item.get("evidence"), f"{path}.evidence")

    inspector.list(output.get("decisions"), "output.decisions", check_decision)
    inspector.list(
        output.get("tasks"),
        "output.tasks",
        lambda item, path: _check_task(inspector, item, path),
    )
    inspector.list(
        output.get("blockers"),
        "output.blockers",
        lambda item, path: _check_blocker(inspector, item, path, output.get("error_code")),
    )

    status = output.get("status")
    if status == "READY_FOR_REVIEW":
        inspector.text(output.get("plan_id"), "output.plan_id")
        inspector.text(output.get("plan_ref"), "output.plan_ref")
        inspector.expect(
            output.get("error_code") is None,
            "output.error_code",
            "deve ser null quando pronta",
        )
        decisions = output.get("decisions")
        inspector.expect(
            isinstance(decisions, list) and len(decisions) > 0,
            "output.decisions",
            "entrega pronta exige decisão",
        )
        tasks = output.get("tasks")
        inspector.expect(
            isinstance(tasks, list) and len(tasks) > 0,
            "output.tasks",
            "entrega pronta exige task",
        )
        if _record(plan_input) and _record(plan_input.get("execution_feedback")):
            expected_task = plan_input["execution_feedback"].get("task_id")
            inspector.expect(
                _nonempty(expected_task)
                and isinstance(tasks, list)
                and any(_record(item) and item.get("task_id") == expected_task for item in tasks),
                "output.tasks",
                "retomada exige a mesma task_id",
            )
    elif status in ("BLOCKED", "FAILED"):
        inspector.expect(
            output.get("error_code") in CODES,
            "output.error_code",
            "código obrigatório para bloqueio/falha",
        )
        for key in ("tasks", "decisions"):
            value = output.get(key)
            inspector.expect(
                isinstance(value, list) and len(value) == 0,
                f"output.{key}",
                "deve estar vazio quando bloqueado ou falho",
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
        plan_input = _read_yaml(input_file) if input_file else _MISSING
        errors = validate_input(data) if kind == "input" else validate_output(data, plan_input)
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
