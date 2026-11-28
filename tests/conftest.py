"""
Isola os testes das imagens pessoais da máquina.

O carrossel lê `img/` por padrão. Se o teste usasse essa pasta, a suíte ficaria
lenta (dezenas de PDFs), dependente de arquivo que não está no git e misturaria
certificado do dono com teste de software. Cada teste aponta para uma pasta
vazia; quem quer testar o carrossel passa a própria pasta de imagens.
"""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def sem_imagens_pessoais(monkeypatch, tmp_path):
    """Aponta PERFIL_IMAGENS para uma pasta vazia em todo teste."""
    monkeypatch.setenv("PERFIL_IMAGENS", str(tmp_path / "sem-imagens"))
