import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

from validate_contract import validate_input, validate_output, yaml  # noqa: E402

PLAN = yaml.safe_load((SCRIPTS.parents[1] / "references" / "planejamento" / "plan.example.yaml").read_text(encoding="utf-8"))


def task(task_id="IMP-001"):
    return {
        "task_id": task_id,
        "objective": "Criar o schema de pedidos no SQL Server.",
        "scope": ["db/migrations/001_pedidos.sql"],
        "acceptance_criteria": ["A migration cria a tabela Pedido com a chave definida no plano."],
        "context_refs": [
            {
                "ref": "org/controle-producao@main",
                "revision": "main",
                "purpose": "repositorio de origem",
            },
            {
                "ref": "planos/PLAN-EXEMPLO.md",
                "revision": "pendente",
                "purpose": "plano",
            },
        ],
    }


def ready(task_id="IMP-001"):
    return {
        "plan_id": PLAN["plan_id"],
        "status": "READY_FOR_REVIEW",
        "summary": "Plano com 1 task de banco.",
        "plan_ref": "planos/PLAN-EXEMPLO.md",
        "decisions": [{
            "decision": "Pedidos migram para SQL Server.",
            "evidence": "spec.md#pedidos",
        }],
        "tasks": [task(task_id)],
        "blockers": [],
        "error_code": None,
    }


def blocked(code):
    return {
        "plan_id": PLAN["plan_id"],
        "status": "BLOCKED",
        "summary": "O plano exige resposta.",
        "plan_ref": None,
        "decisions": [],
        "tasks": [],
        "blockers": [{
            "question": "Qual cardinalidade vale?",
            "impact": "Não há tasks sem essa decisão.",
            "evidence": "spec.md#pedidos contradiz o código.",
            "owner": "Solicitante",
        }],
        "error_code": code,
    }


class ValidateContractTest(unittest.TestCase):
    def test_entrada_exige_insumos(self):
        self.assertEqual(validate_input(PLAN), [])
        feedback = {
            "task_id": "IMP-001",
            "error_code": "PLAN_CLARIFICATION_REQUIRED",
            "blockers": [],
        }
        self.assertEqual(validate_input({**PLAN, "execution_feedback": feedback}), [])
        patches = [
            {"source_refs": []},
            {"source_refs": [{"ref": "spec.md", "purpose": "regras"}]},
            {"objective": " "},
            {"repository_ref": 7},
            {"stack": "FastAPI"},
            {"execution_feedback": {**feedback, "error_code": "DIRECTION_REQUIRED"}},
        ]
        for patch in patches:
            with self.subTest(patch=patch):
                self.assertGreater(len(validate_input({**PLAN, **patch})), 0)

    def test_entrega_pronta_exige_plano_decisoes_e_tasks(self):
        self.assertEqual(validate_output(ready(), PLAN), [])
        com_workspace = ready()
        com_workspace["tasks"][0]["repository_ref"] = "projects/app"
        self.assertEqual(validate_output(com_workspace, PLAN), [])
        sem_pendente = task()
        sem_pendente["context_refs"] = [
            {"ref": "org/app@main", "revision": "main", "purpose": "repositorio de origem"},
            {"ref": "planos/PLAN-EXEMPLO.md", "revision": "v1", "purpose": "plano"},
        ]
        mesma_referencia = task()
        mesma_referencia["context_refs"] = [{
            "ref": "org/app@main",
            "revision": "pendente",
            "purpose": "repositorio de origem",
        }]
        com_skill = task()
        com_skill["skill"] = "implement_sql_server"
        patches = [
            {"plan_id": "outro-plano"},
            {"plan_ref": None},
            {"decisions": []},
            {"decisions": [{"decision": "Migrar pedidos."}]},
            {"tasks": []},
            {"tasks": [sem_pendente]},
            {"tasks": [mesma_referencia]},
            {"tasks": [com_skill]},
            {"tasks": [{**task(), "acceptance_criteria": []}]},
            {"tasks": [{**task(), "repository_ref": " "}]},
            {"error_code": "DIRECTION_REQUIRED"},
            {"status": "INCOMPLETE"},
        ]
        for patch in patches:
            with self.subTest(patch=patch):
                self.assertGreater(len(validate_output({**ready(), **patch}, PLAN)), 0)

    def test_pronta_pode_listar_tasks_omitidas(self):
        result = ready()
        result["blockers"] = [{
            "question": "Qual é o contrato oficial do SSO iDigital?",
            "impact": "A task de SSO não foi emitida.",
            "evidence": "TDD_agente_planejamento.md seção 3.3",
            "owner": "Identidade/arquitetura",
        }]
        self.assertEqual(validate_output(result, PLAN), [])

    def test_bloqueio_nao_traz_tasks_nem_decisoes(self):
        for code in ("PLAN_CLARIFICATION_REQUIRED", "DIRECTION_REQUIRED"):
            with self.subTest(code=code):
                self.assertEqual(validate_output(blocked(code), PLAN), [])
        self.assertGreater(len(validate_output({**blocked("DIRECTION_REQUIRED"), "tasks": [task()]}, PLAN)), 0)
        self.assertGreater(
            len(validate_output({**blocked("DIRECTION_REQUIRED"), "decisions": ready()["decisions"]}, PLAN)),
            0,
        )
        self.assertGreater(len(validate_output({**blocked("DIRECTION_REQUIRED"), "blockers": []}, PLAN)), 0)
        self.assertGreater(len(validate_output({**blocked("DIRECTION_REQUIRED"), "error_code": None}, PLAN)), 0)

    def test_tradeoff_exige_opcoes_e_recomendacao(self):
        result = blocked("TRADEOFF_DECISION_REQUIRED")
        self.assertGreater(len(validate_output(result, PLAN)), 0)
        result["blockers"][0]["options"] = [
            "Manter a cardinalidade 1:N descrita na especificação.",
            "Adotar a cardinalidade N:N vista no código.",
        ]
        result["blockers"][0]["recommendation"] = "Manter a cardinalidade da especificação."
        self.assertEqual(validate_output(result, PLAN), [])

    def test_falha_exige_direcionamento_e_id_ausente_e_null(self):
        self.assertEqual(
            validate_output({**blocked("DIRECTION_REQUIRED"), "status": "FAILED"}, PLAN),
            [],
        )
        self.assertGreater(
            len(validate_output({**blocked("PLAN_CLARIFICATION_REQUIRED"), "status": "FAILED"}, PLAN)),
            0,
        )
        self.assertEqual(
            validate_output({**blocked("PLAN_CLARIFICATION_REQUIRED"), "plan_id": None}, {}),
            [],
        )

    def test_retomada_devolve_a_mesma_task(self):
        feedback = {
            "task_id": "IMP-009",
            "error_code": "PLAN_CLARIFICATION_REQUIRED",
            "blockers": [],
        }
        pedido = {**PLAN, "execution_feedback": feedback}
        self.assertEqual(validate_output(ready("IMP-009"), pedido), [])
        self.assertGreater(len(validate_output(ready("IMP-001"), pedido)), 0)
        self.assertEqual(validate_output(blocked("PLAN_CLARIFICATION_REQUIRED"), pedido), [])

    def test_cli_valida_arquivos_e_preserva_entrada(self):
        script = SCRIPTS / "validate_contract.py"

        def run(*args):
            return subprocess.run(
                [sys.executable, str(script), *args],
                capture_output=True,
                text=True,
                check=False,
            )

        with tempfile.TemporaryDirectory(prefix="planning-contract-") as directory:
            directory = Path(directory)
            input_path = directory / "pedido.yaml"
            output_path = directory / "output.yaml"
            content = yaml.safe_dump(PLAN)
            input_path.write_text(content, encoding="utf-8")
            output_path.write_text(yaml.safe_dump(ready()), encoding="utf-8")
            self.assertEqual(run("input", str(input_path)).returncode, 0)
            self.assertEqual(run("output", str(output_path), "--input", str(input_path)).returncode, 0)
            self.assertEqual(run("output", str(output_path), "--input").returncode, 2)
            output_path.write_text(yaml.safe_dump({**ready(), "plan_id": "wrong"}), encoding="utf-8")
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
