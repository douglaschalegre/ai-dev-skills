"""Agrupa as tasks de um plano em ondas a partir das dependências."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _runtime import require_yaml  # noqa: E402

yaml = require_yaml()

sys.path.insert(0, str(Path(__file__).resolve().parent))

from aprovar_plano import tasks_for_plan  # noqa: E402

USAGE = "Uso: python3 ondas.py <plano.md> [--tasks-dir tasks]"
READY = "READY_FOR_REVIEW"


def saida_status(tasks_dir: Path, task_id: str):
    path = tasks_dir / f"{task_id}.saida.yaml"
    if not path.is_file():
        return None
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError:
        return None
    if not isinstance(data, dict):
        return None
    status = data.get("status")
    return status if isinstance(status, str) else None


def build_waves(tasks: list[dict], statuses: dict[str, str | None]) -> dict:
    by_id = {}
    for task in tasks:
        task_id = task.get("task_id")
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("task sem task_id")
        if task_id in by_id:
            raise ValueError(f"task_id repetido: {task_id}")
        by_id[task_id] = task
    deps_of = {}
    for task_id, task in by_id.items():
        raw = task.get("dependencies") or []
        if not isinstance(raw, list) or not all(isinstance(item, str) for item in raw):
            raise ValueError(f"{task_id} tem dependencies inválidas")
        missing = [item for item in raw if item not in by_id]
        if missing:
            raise ValueError(f"{task_id} depende de {missing[0]}, que não está no plano")
        deps_of[task_id] = raw
    skipped = sorted(
        task_id for task_id, status in statuses.items() if status == READY and task_id in by_id
    )
    remaining = set(by_id) - set(skipped)
    satisfied = set(skipped)
    waves = []
    while remaining:
        ready = sorted(
            task_id for task_id in remaining if set(deps_of[task_id]) <= satisfied
        )
        if not ready:
            raise ValueError("ciclo nas dependências")
        waves.append(ready)
        satisfied.update(ready)
        remaining.difference_update(ready)
    return {"waves": waves, "skipped": skipped}


def waves_for_plan(plan_path: Path, tasks_dir: Path) -> dict:
    selected = [data for _, data in tasks_for_plan(tasks_dir, plan_path)]
    statuses = {
        data["task_id"]: saida_status(tasks_dir, data["task_id"])
        for data in selected
        if isinstance(data.get("task_id"), str)
    }
    return build_waves(selected, statuses)


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(USAGE, file=sys.stderr)
        return 2
    plan_path = Path(argv[1])
    tasks_dir = Path("tasks")
    if "--tasks-dir" in argv:
        index = argv.index("--tasks-dir")
        if index + 1 >= len(argv):
            print(USAGE, file=sys.stderr)
            return 2
        tasks_dir = Path(argv[index + 1])
    if not plan_path.is_file():
        print(f"plano não encontrado: {plan_path}", file=sys.stderr)
        return 1
    try:
        result = waves_for_plan(plan_path, tasks_dir)
    except yaml.YAMLError:
        print("YAML inválido no arquivo informado.", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(yaml.safe_dump(result, allow_unicode=True, sort_keys=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
