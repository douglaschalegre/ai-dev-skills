import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import _runtime as runtime


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env = Path(self.tmp.name) / "shared-skills-venv"
        self.python = self.env / "interpreter-discovered-by-venv"
        self.python.parent.mkdir()
        self.python.touch()
        self.packages = str(self.env / "packages-discovered-by-python")
        self.context = SimpleNamespace(env_exe=str(self.python), env_exec_cmd=str(self.python))
        self.builder = Mock()
        self.builder.ensure_directories.return_value = self.context
        self.module = object()
        self.run = Mock(return_value=SimpleNamespace(returncode=0, stdout=self.packages + "\n"))
        for patcher in (
            patch.object(runtime, "runtime_path", return_value=self.env),
            patch.object(runtime.venv, "EnvBuilder", return_value=self.builder),
            patch.object(runtime, "importlib", Mock(import_module=Mock(return_value=self.module))),
            patch.object(runtime.sys, "path", sys.path.copy()),
            patch.object(runtime.subprocess, "run", self.run),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_reuses_shared_venv_and_uses_discovered_paths(self):
        self.assertIs(runtime.load_yaml(), self.module)
        self.builder.create.assert_not_called()
        self.builder.ensure_directories.assert_called_once_with(str(self.env))
        self.assertEqual(sys.path[0], self.packages)
        self.run.assert_called_once()
        self.assertEqual(self.run.call_args.args[0][0], str(self.python))

    def test_creates_venv_and_installs_only_when_dependency_is_missing(self):
        self.python.unlink()
        self.run.side_effect = [SimpleNamespace(returncode=1, stdout=self.packages + "\n"), Mock()]
        self.assertIs(runtime.load_yaml(), self.module)
        self.builder.create.assert_called_once_with(self.env)
        install = self.run.call_args
        self.assertEqual(install.args[0][0], str(self.python))
        self.assertIn("pip", install.args[0])
        self.assertEqual(install.args[0][-1], "PyYAML>=6.0.3,<7")
        self.assertIs(install.kwargs["stdout"], install.kwargs["stderr"])

    def test_install_failure_reports_tool_environment(self):
        self.run.side_effect = [SimpleNamespace(returncode=1, stdout=self.packages), subprocess.CalledProcessError(1, "pip")]
        with self.assertRaisesRegex(RuntimeError, "ambiente isolado"):
            runtime.load_yaml()

    def test_broken_interpreter_does_not_attempt_install(self):
        self.run.return_value = SimpleNamespace(returncode=2, stdout="")
        with self.assertRaisesRegex(RuntimeError, "ambiente isolado"):
            runtime.load_yaml()
        self.run.assert_called_once()


class LocationTests(unittest.TestCase):
    def test_venv_belongs_to_skill_independently_of_project(self):
        expected = Path(runtime.__file__).resolve().parents[1] / ".venv" / sys.implementation.cache_tag
        previous = Path.cwd()
        with tempfile.TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp)
                self.assertEqual(runtime.runtime_path(), expected)
            finally:
                os.chdir(previous)

    def test_links_to_same_installation_share_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            target = path / "shared-skill/scripts/_runtime.py"
            target.parent.mkdir(parents=True)
            target.touch()
            link = path / "project-script.py"
            try:
                link.symlink_to(target)
            except OSError:
                self.skipTest("O sistema não permite criar links simbólicos nesta execução.")
            with patch.object(runtime, "__file__", str(target)):
                expected = runtime.runtime_path()
            with patch.object(runtime, "__file__", str(link)):
                self.assertEqual(runtime.runtime_path(), expected)


if __name__ == "__main__":
    unittest.main()
