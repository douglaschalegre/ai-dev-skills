import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

from validate_contract import validate_input, validate_output, yaml  # noqa: E402

TASK = yaml.safe_load((SCRIPTS.parents[1] / "references" / "implementacao" / "task.example.yaml").read_text(encoding="utf-8"))


def ready():
    return {
        "task_id": TASK["task_id"],
        "status": "READY_FOR_REVIEW",
        "summary": "Alteração implementada e testada.",
        "implementation_ref": "workspace / feature/task",
        "changed_files": ["app/routers/consulta.py"],
        "artifacts": [{"path": "app/routers/consulta.py", "kind": "code"}],
        "validation": [{"check": "teste da task", "result": "PASS", "evidence": "Casos definidos passaram."}],
        "blockers": [],
        "error_code": None,
    }


def blocked(code):
    return {
        "task_id": TASK["task_id"],
        "status": "BLOCKED",
        "summary": "A execução exige resposta.",
        "implementation_ref": None,
        "changed_files": [],
        "artifacts": [],
        "validation": [],
        "blockers": [{
            "question": "Qual decisão deve ser aplicada?",
            "impact": "O comportamento depende da decisão.",
            "evidence": "A referência não especifica o caso.",
            "owner": "Planejamento",
        }],
        "error_code": code,
    }


class ValidateContractTest(unittest.TestCase):
    def test_entrada_exige_criterios_e_referencias(self):
        self.assertEqual(validate_input(TASK), [])
        patches = [
            {"acceptance_criteria": []},
            {"context_refs": []},
            {"context_refs": [{"ref": "plan.md", "purpose": "plano"}]},
            {"objective": " "},
            {"scope": "server"},
            {"sso_spec": "spec.md"},
        ]
        for patch in patches:
            with self.subTest(patch=patch):
                self.assertGreater(len(validate_input({**TASK, **patch})), 0)

    def test_entrega_pronta_exige_identidade_e_validacao(self):
        self.assertEqual(validate_output(ready(), TASK), [])
        patches = [
            {"task_id": "outra-task"},
            {"implementation_ref": None},
            {"validation": []},
            {"validation": [{"check": "teste", "result": "FAIL", "evidence": "Falhou."}]},
            {"blockers": blocked("DIRECTION_REQUIRED")["blockers"]},
            {"error_code": "DIRECTION_REQUIRED"},
            {"status": "INCOMPLETE"},
            {"validation": [{"check": "teste", "result": "PASS", "evidence": ""}]},
        ]
        for patch in patches:
            with self.subTest(patch=patch):
                self.assertGreater(len(validate_output({**ready(), **patch}, TASK)), 0)

    def test_bloqueio_usa_o_mesmo_contrato_sem_alteracoes(self):
        for code in ("PLAN_CLARIFICATION_REQUIRED", "DIRECTION_REQUIRED"):
            with self.subTest(code=code):
                self.assertEqual(validate_output(blocked(code), TASK), [])
        self.assertGreater(len(validate_output({**blocked("DIRECTION_REQUIRED"), "blockers": []})), 0)
        self.assertGreater(len(validate_output({**blocked("DIRECTION_REQUIRED"), "error_code": None})), 0)

    def test_tradeoff_exige_opcoes_e_recomendacao(self):
        result = blocked("TRADEOFF_DECISION_REQUIRED")
        self.assertGreater(len(validate_output(result, TASK)), 0)
        result["blockers"][0]["options"] = [
            "Opção A: menor custo, menor flexibilidade.",
            "Opção B: maior custo, maior flexibilidade.",
        ]
        result["blockers"][0]["recommendation"] = "Opção A atende ao escopo atual."
        self.assertEqual(validate_output(result, TASK), [])

    def test_falha_exige_direcionamento_e_id_ausente_e_null(self):
        self.assertEqual(
            validate_output({**blocked("DIRECTION_REQUIRED"), "status": "FAILED"}, TASK),
            [],
        )
        self.assertGreater(
            len(validate_output({**blocked("PLAN_CLARIFICATION_REQUIRED"), "status": "FAILED"}, TASK)),
            0,
        )
        self.assertEqual(
            validate_output({**blocked("PLAN_CLARIFICATION_REQUIRED"), "task_id": None}, {}),
            [],
        )

    def test_cli_valida_arquivos_e_preserva_entrada(self):
        script = SCRIPTS / "validate_contract.py"

        def run(*args):
            return subprocess.run(
                [sys.executable, str(script), *args],
                capture_output=True,
                text=True,
                check=False,
            )

        with tempfile.TemporaryDirectory(prefix="implementation-contract-") as directory:
            directory = Path(directory)
            input_path = directory / "task.yaml"
            output_path = directory / "output.yaml"
            content = yaml.safe_dump(TASK)
            input_path.write_text(content, encoding="utf-8")
            output_path.write_text(yaml.safe_dump(ready()), encoding="utf-8")
            self.assertEqual(run("input", str(input_path)).returncode, 0)
            self.assertEqual(run("output", str(output_path), "--input", str(input_path)).returncode, 0)
            self.assertEqual(run("output", str(output_path), "--input").returncode, 2)
            output_path.write_text(yaml.safe_dump({**ready(), "task_id": "wrong"}), encoding="utf-8")
            self.assertEqual(run("output", str(output_path), "--input", str(input_path)).returncode, 1)
            output_path.write_text('{ "segredo": "NAO_IMPRIMIR"', encoding="utf-8")
            malformed = run("output", str(output_path))
            self.assertEqual(malformed.returncode, 2)
            self.assertNotIn("NAO_IMPRIMIR", malformed.stderr)
            for invalid in (
                "summary: [NAO_IMPRIMIR\n",
                "!!python/object/apply:builtins.str [NAO_IMPRIMIR]\n",
                "task_id: IMP-001\n---\ntask_id: IMP-002\n",
            ):
                output_path.write_text(invalid, encoding="utf-8")
                rejected = run("output", str(output_path))
                self.assertEqual(rejected.returncode, 2)
                self.assertNotIn("NAO_IMPRIMIR", rejected.stderr)
            self.assertEqual(input_path.read_text(encoding="utf-8"), content)


if __name__ == "__main__":
    unittest.main()
