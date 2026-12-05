"""Roda os testes visuais (Playwright/Node) quando o ambiente tem Node e Playwright.

  node tests/visual/teste_visual.js      # direto, com capturas em tests/visual/saida/
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _has_playwright() -> bool:
    if not shutil.which("node"):
        return False
    r = subprocess.run(["node", "-e", "require('playwright')"], cwd=ROOT, capture_output=True)
    return r.returncode == 0


@pytest.mark.skipif(not _has_playwright(), reason="Node + Playwright não disponíveis")
def test_visual_suite():
    r = subprocess.run(["node", "tests/visual/teste_visual.js"], cwd=ROOT, capture_output=True, text=True,
                       timeout=600, env={**__import__("os").environ, "PYTHON": sys.executable})
    print(r.stdout[-4000:])
    assert r.returncode == 0, r.stdout[-4000:] + r.stderr[-2000:]
