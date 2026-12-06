"""PyYAML no ambiente de ferramentas compartilhado desta skill."""
from __future__ import annotations

import importlib
from pathlib import Path
import subprocess
import sys
import venv

DEPENDENCIES = ("PyYAML>=6.0.3,<7",)


def runtime_path():
    return Path(__file__).resolve().parents[1] / ".venv" / sys.implementation.cache_tag


def load_yaml():
    try:
        runtime = runtime_path()
        builder = venv.EnvBuilder(with_pip=True)
        # venv descobre os caminhos do interpretador para o sistema em uso.
        context = builder.ensure_directories(str(runtime))
        if not Path(context.env_exe).is_file():
            print("Preparando ambiente de ferramentas da skill...", file=sys.stderr)
            builder.create(runtime)
        # O próprio interpretador informa onde suas dependências são instaladas.
        probe = subprocess.run(
            [context.env_exec_cmd, "-I", "-c",
             "import importlib.util, sysconfig; print(sysconfig.get_path('purelib')); "
             "raise SystemExit(importlib.util.find_spec('yaml') is None)"],
            capture_output=True,
            text=True,
            check=False,
        )
        if probe.returncode == 1:
            print("Instalando dependências no ambiente da skill...", file=sys.stderr)
            subprocess.run(
                [context.env_exec_cmd, "-I", "-m", "pip", "--isolated", "install",
                 "--disable-pip-version-check", *DEPENDENCIES],
                check=True,
                stdout=sys.stderr,
                stderr=sys.stderr,
            )
        elif probe.returncode != 0:
            raise RuntimeError("Não foi possível consultar o Python do ambiente da skill.")
        packages = probe.stdout.strip()
        if not packages:
            raise RuntimeError("Python não informou o diretório de dependências da skill.")
        if packages not in sys.path:
            sys.path.insert(0, packages)
        importlib.invalidate_caches()
        return importlib.import_module("yaml")
    except (OSError, ValueError, subprocess.CalledProcessError, ImportError, RuntimeError) as exc:
        raise RuntimeError(
            "Não foi possível preparar o ambiente isolado da skill. "
            "Verifique Python com pip/venv, rede e escrita na instalação da skill. "
            "Não instale dependências na aplicação."
        ) from exc


def require_yaml():
    try:
        return load_yaml()
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2) from None
