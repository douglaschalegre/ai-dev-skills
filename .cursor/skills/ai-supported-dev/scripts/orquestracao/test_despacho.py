import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

from aprovar_plano import approve_plan, yaml  # noqa: E402
from ondas import build_waves, waves_for_plan, saida_status  # noqa: E402

PLAN_REF = "planos/PLAN-EXEMPLO.md"


def task(task_id, dependencies=None, plan_ref=PLAN_REF, revision="pendente"):
    return {
        "task_id": task_id,
        "objective": f"Entregar {task_id}.",
        "repository_ref": "projects/app",
        "scope": [f"app/{task_id}"],
        "acceptance_criteria": [f"{task_id} atende o critério."],
        "context_refs": [
            {
                "ref": "projects/origem",
                "revision": "atual",
                "purpose": "repositorio de origem",
            },
            {
                "ref": plan_ref,
                "revision": revision,
                "purpose": "plano de migração",
            },
        ],
        "dependencies": dependencies or [],
    }


def propag_graph():
    return [
        task("IMP-001"),
        task("IMP-002", ["IMP-001"]),
        task("IMP-003", ["IMP-002"]),
        task("IMP-004", ["IMP-001"]),
        task("IMP-005", ["IMP-001", "IMP-002"]),
        task("IMP-006", ["IMP-003", "IMP-005"]),
        task("IMP-007", ["IMP-006"]),
    ]


class ApproveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.plan = self.root / "planos" / "PLAN-EXEMPLO.md"
        self.plan.parent.mkdir()
        self.tasks = self.root / "tasks"
        self.tasks.mkdir()
        self.plan.write_text(
            "# Plano PLAN-EXEMPLO\n\n- Revisão: pendente\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.tmp.cleanup()

    def write_tasks(self, items):
        for item in items:
            path = self.tasks / f"{item['task_id']}.yaml"
            path.write_text(yaml.safe_dump(item, allow_unicode=True, sort_keys=False), encoding="utf-8")

    def test_aprova_plano_e_so_a_revisao_desse_plano(self):
        other = task("IMP-009", plan_ref="planos/PLAN-OUTRO.md")
        self.write_tasks([task("IMP-001"), other])
        updated = approve_plan(self.plan, self.tasks)
        self.assertEqual(updated, ["IMP-001"])
        approved = yaml.safe_load((self.tasks / "IMP-001.yaml").read_text(encoding="utf-8"))
        self.assertEqual(approved["context_refs"][0]["revision"], "atual")
        self.assertEqual(approved["context_refs"][1]["revision"], "aprovada")
        untouched = yaml.safe_load((self.tasks / "IMP-009.yaml").read_text(encoding="utf-8"))
        self.assertEqual(untouched["context_refs"][1]["revision"], "pendente")
        self.assertIn("- Revisão: aprovada", self.plan.read_text(encoding="utf-8"))

    def test_segunda_execucao_nao_altera_arquivos(self):
        self.write_tasks([task("IMP-001")])
        approve_plan(self.plan, self.tasks)
        plan_bytes = self.plan.read_bytes()
        task_bytes = (self.tasks / "IMP-001.yaml").read_bytes()
        updated = approve_plan(self.plan, self.tasks)
        self.assertEqual(updated, [])
        self.assertEqual(self.plan.read_bytes(), plan_bytes)
        self.assertEqual((self.tasks / "IMP-001.yaml").read_bytes(), task_bytes)

    def test_cli(self):
        self.write_tasks([task("IMP-001")])
        completed = subprocess.run(
            [sys.executable, str(SCRIPTS / "aprovar_plano.py"), str(self.plan), "--tasks-dir", str(self.tasks)],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(yaml.safe_load(completed.stdout), {"updated": ["IMP-001"]})


class WaveTests(unittest.TestCase):
    def test_le_saida_yaml_e_rejeita_documento_invalido(self):
        with tempfile.TemporaryDirectory() as tmp:
            tasks = Path(tmp)
            output = tasks / "IMP-001.saida.yaml"
            self.assertIsNone(saida_status(tasks, "IMP-001"))
            output.write_text("status: READY_FOR_REVIEW\n", encoding="utf-8")
            self.assertEqual(saida_status(tasks, "IMP-001"), "READY_FOR_REVIEW")
            for invalid in ("status: [\n", "- READY_FOR_REVIEW\n"):
                output.write_text(invalid, encoding="utf-8")
                self.assertIsNone(saida_status(tasks, "IMP-001"))

    def test_sete_tasks_design_depois_da_ultima_interface(self):
        statuses = {item["task_id"]: None for item in propag_graph()}
        result = build_waves(propag_graph(), statuses)
        self.assertEqual(
            result["waves"],
            [
                ["IMP-001"],
                ["IMP-002", "IMP-004"],
                ["IMP-003", "IMP-005"],
                ["IMP-006"],
                ["IMP-007"],
            ],
        )
        self.assertEqual(result["skipped"], [])

    def test_pula_saida_pronta_e_desbloqueia_a_onda_seguinte(self):
        statuses = {item["task_id"]: None for item in propag_graph()}
        statuses["IMP-001"] = "READY_FOR_REVIEW"
        result = build_waves(propag_graph(), statuses)
        self.assertEqual(result["skipped"], ["IMP-001"])
        self.assertEqual(result["waves"][0], ["IMP-002", "IMP-004"])

    def test_saida_bloqueada_permanece_na_onda(self):
        statuses = {"IMP-001": "BLOCKED"}
        result = build_waves([task("IMP-001")], statuses)
        self.assertEqual(result["waves"], [["IMP-001"]])
        self.assertEqual(result["skipped"], [])

    def test_ciclo_falha(self):
        with self.assertRaises(ValueError):
            build_waves(
                [task("IMP-001", ["IMP-002"]), task("IMP-002", ["IMP-001"])],
                {"IMP-001": None, "IMP-002": None},
            )

    def test_cli_ignora_task_de_outro_plano(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = root / "planos" / "PLAN-EXEMPLO.md"
            plan.parent.mkdir()
            plan.write_text("- Revisão: aprovada\n", encoding="utf-8")
            tasks = root / "tasks"
            tasks.mkdir()
            for item in (task("IMP-001"), task("IMP-009", plan_ref="planos/PLAN-OUTRO.md")):
                (tasks / f"{item['task_id']}.yaml").write_text(
                    yaml.safe_dump(item),
                    encoding="utf-8",
                )
            self.assertEqual(
                waves_for_plan(plan, tasks)["waves"],
                [["IMP-001"]],
            )
            completed = subprocess.run(
                [sys.executable, str(SCRIPTS / "ondas.py"), str(plan), "--tasks-dir", str(tasks)],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(yaml.safe_load(completed.stdout)["waves"], [["IMP-001"]])


if __name__ == "__main__":
    unittest.main()
