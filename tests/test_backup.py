"""
Testes do backup do README em uso.

O que se prova aqui:
1. o arquivo existente é copiado byte a byte e o original fica intacto;
2. primeira geração (arquivo ainda ausente) não cria pasta nem arquivo vazio;
3. dois backups seguidos não se sobrescrevem;
4. `perfil.py gerar` chama o backup antes de sobrescrever o README.

Nenhum teste toca a rede: todos usam `--offline`, e a pasta de backups é
redirecionada para `tmp_path` (o repositório não ganha lixo de teste).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import backup  # noqa: E402
import perfil  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
PERFIL_EXEMPLO = RAIZ / "examples" / "perfil.exemplo.yaml"


def test_backup_copia_o_conteudo_e_nao_toca_no_original(tmp_path):
    """A cópia leva o nome do usuário e o original continua igual."""
    origem = tmp_path / "README.md"
    origem.write_text("# versão antiga\n", encoding="utf-8")

    copia = backup.fazer(origem, "Ana Exemplo", tmp_path / "backups")

    assert copia is not None
    assert copia.parent.name == "ana-exemplo"
    assert "ana-exemplo" in copia.name
    assert copia.read_text(encoding="utf-8") == "# versão antiga\n"
    assert origem.read_text(encoding="utf-8") == "# versão antiga\n"


def test_sem_arquivo_nao_cria_backup_nem_pasta(tmp_path):
    """Primeira geração não tem o que preservar: nada é criado."""
    assert backup.fazer(tmp_path / "nao-existe.md", "ana", tmp_path / "backups") is None
    assert not (tmp_path / "backups").exists()


def test_dois_backups_no_mesmo_segundo_nao_se_sobrescrevem(tmp_path):
    """Duas cópias seguidas ganham nomes diferentes."""
    origem = tmp_path / "README.md"
    origem.write_text("texto\n", encoding="utf-8")

    primeira = backup.fazer(origem, "ana", tmp_path / "backups")
    segunda = backup.fazer(origem, "ana", tmp_path / "backups")

    assert primeira != segunda
    assert primeira.exists() and segunda.exists()


def test_usuario_seguro_vira_nome_de_arquivo():
    """Espaço, acento e barra não podem virar caminho inválido."""
    assert backup.usuario_seguro("Ana Exemplo") == "ana-exemplo"
    assert backup.usuario_seguro("José / Teste") == "jose-teste"
    assert backup.usuario_seguro("   ") == backup.USUARIO_DESCONHECIDO


def test_gerar_faz_backup_antes_de_sobrescrever(tmp_path, monkeypatch):
    """A segunda geração preserva o README da primeira."""
    monkeypatch.setattr(backup, "PASTA_PADRAO", tmp_path / "backups")
    usuario = backup.nome_do_usuario(PERFIL_EXEMPLO)

    argumentos = [
        "gerar",
        "--perfil",
        str(PERFIL_EXEMPLO),
        "--saida",
        str(tmp_path / "saidas"),
        "--offline",
    ]
    assert perfil.main(argumentos + ["--template", "minimal"]) == 0
    primeira_versao = (tmp_path / "saidas" / "README.md").read_text(encoding="utf-8")

    assert perfil.main(argumentos + ["--template", "dark-terminal"]) == 0

    copias = backup.listar(usuario, tmp_path / "backups")
    assert len(copias) == 1
    assert copias[0].read_text(encoding="utf-8") == primeira_versao
