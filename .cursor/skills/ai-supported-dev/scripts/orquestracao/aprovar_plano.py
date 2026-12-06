"""Grava a aprovação humana de um plano e das tasks que o referenciam."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _runtime import require_yaml  # noqa: E402

yaml = require_yaml()

PENDING = "pendente"
APPROVED = "aprovada"
PENDING_LINE = "- Revisão: pendente"
APPROVED_LINE = "- Revisão: aprovada"
USAGE = "Uso: python3 aprovar_plano.py <plano.md> [--tasks-dir tasks]"


def points_at_plan(ref: str, plan_path: Path) -> bool:
    if not isinstance(ref, str) or not ref.strip():
        return False
    left = Path(ref)
    if left.as_posix() == plan_path.as_posix():
        return True
    if left.name == plan_path.name and left.parent.as_posix() == plan_path.parent.as_posix():
        return True
    try:
        if left.resolve() == plan_path.resolve():
            return True
    except OSError:
        pass
    ref_posix = left.as_posix().lstrip("./")
    return plan_path.as_posix().endswith("/" + ref_posix)


def tasks_for_plan(tasks_dir: Path, plan_path: Path) -> list[tuple[Path, dict]]:
    found = []
    if not tasks_dir.is_dir():
        return found
    for path in sorted(tasks_dir.glob("*.yaml")):
        if path.name.endswith(".saida.yaml"):
            continue
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        refs = data.get("context_refs") if isinstance(data, dict) else None
        if not isinstance(refs, list):
            continue
        if any(
            isinstance(item, dict) and points_at_plan(item.get("ref", ""), plan_path)
            for item in refs
        ):
            found.append((path, data))
    return found


def approve_plan(plan_path: Path, tasks_dir: Path) -> list[str]:
    text = plan_path.read_text(encoding="utf-8")
    if PENDING_LINE not in text and APPROVED_LINE not in text:
        raise ValueError("o plano não tem linha de revisão")
    if PENDING_LINE in text:
        plan_path.write_text(
            text.replace(PENDING_LINE, APPROVED_LINE, 1),
            encoding="utf-8",
        )
    updated = []
    for path, data in tasks_for_plan(tasks_dir, plan_path):
        changed = False
        for item in data.get("context_refs", []):
            if not isinstance(item, dict):
                continue
            if not points_at_plan(item.get("ref", ""), plan_path):
                continue
            if item.get("revision") == PENDING:
                item["revision"] = APPROVED
                changed = True
        if changed:
            path.write_text(
                yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
                encoding="utf-8",
            )
            updated.append(data.get("task_id", path.stem))
    return updated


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
        updated = approve_plan(plan_path, tasks_dir)
    except yaml.YAMLError:
        print("YAML inválido no arquivo informado.", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(yaml.safe_dump({"updated": updated}, allow_unicode=True, sort_keys=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
