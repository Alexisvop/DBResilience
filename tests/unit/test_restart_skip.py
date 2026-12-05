import os
import subprocess
import sys
from pathlib import Path


def test_restart_skip_precedes_every_database_fixture():
    root = Path(__file__).resolve().parents[2]
    probe = """
import pytest
class Guard:
    def pytest_fixture_setup(self, fixturedef, request):
        if fixturedef.argname in {'lab_config', 'db'}:
            pytest.fail('Database fixture requested by an opted-out restart test')
raise SystemExit(pytest.main([
    'tests/integration/test_z_restart.py', '-q', '-p', 'no:cacheprovider'
], plugins=[Guard()]))
"""
    env = {
        **os.environ,
        "DBR_INTEGRATION": "1",
        "DBR_RESTART": "0",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTEST_ADDOPTS": "",
    }
    result = subprocess.run(
        [sys.executable, "-B", "-c", probe],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "1 skipped" in result.stdout
    assert "Database fixture requested" not in result.stdout
