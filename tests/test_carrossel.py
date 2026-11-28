"""
Testes do carrossel de certificados.

O que se prova aqui:
1. imagem na pasta vira SVG com as imagens embutidas e animação de deslize;
2. pasta vazia não deixa seção órfã nem SVG antigo no disco;
3. certificado novo entra na geração seguinte, sem passo manual;
4. PDF é lido quando o PyMuPDF está instalado;
5. o nome do arquivo entra como título acessível do slide.

Nenhum teste toca a rede: as imagens são criadas na pasta temporária.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import perfil  # noqa: E402
from perfil_adaptativo import carrossel  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
PERFIL_EXEMPLO = RAIZ / "examples" / "perfil.exemplo.yaml"


def _imagem(caminho: Path, cor: tuple[int, int, int] = (30, 90, 160)) -> Path:
    """Cria uma imagem pequena para o teste, sem depender de arquivo do projeto."""
    from PIL import Image

    caminho.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (480, 320), cor).save(caminho)
    return caminho


def test_documento_em_pdf_e_imagem_conta_uma_vez_so(tmp_path):
    """PDF e imagem exportada do mesmo certificado não geram dois slides."""
    pytest.importorskip("PIL")
    pasta = tmp_path / "img"
    _imagem(pasta / "Diploma.png")
    _imagem(pasta / "Diploma_page-0001.jpg", (200, 200, 200))
    (pasta / "Diploma.pdf").write_bytes(b"%PDF-1.4 teste")

    arquivos = carrossel.listar(pasta)

    assert [arquivo.name for arquivo in arquivos] == ["Diploma.pdf"]


def test_imagens_viram_svg_com_deslize_e_setas(tmp_path):
    """Duas imagens geram trilho animado, setas e contador."""
    pytest.importorskip("PIL")
    pasta = tmp_path / "img"
    _imagem(pasta / "01-curso.png")
    _imagem(pasta / "02-diploma.png", (160, 60, 60))

    referencia = carrossel.gerar(tmp_path / "saida", pasta)
    svg = (tmp_path / "saida" / referencia).read_text(encoding="utf-8")

    assert referencia.startswith("graficos/certificados-")
    assert svg.startswith("<svg")
    assert svg.count("<image ") == 3, "dois slides + a cópia que fecha o ciclo"
    assert "animateTransform" in svg, "o carrossel desliza, não fica parado"
    assert "1 / 2" in svg and "2 / 2" in svg
    assert "<title>01-curso</title>" in svg
    assert "data:image/jpeg;base64," in svg


def test_pasta_vazia_nao_gera_e_remove_o_antigo(tmp_path):
    """Sem imagem, a seção some e o SVG anterior é apagado."""
    pytest.importorskip("PIL")
    pasta = tmp_path / "img"
    _imagem(pasta / "01-curso.png")

    referencia = carrossel.gerar(tmp_path / "saida", pasta)
    assert referencia

    (pasta / "01-curso.png").unlink()
    assert carrossel.gerar(tmp_path / "saida", pasta) == ""
    assert not list((tmp_path / "saida" / "graficos").glob("certificados*.svg"))


def test_versao_no_nome_muda_quando_o_conteudo_muda(tmp_path):
    """Conteúdo novo não pode ficar preso no cache do proxy do GitHub."""
    pytest.importorskip("PIL")
    pasta = tmp_path / "img"
    _imagem(pasta / "01-curso.png")

    primeira = carrossel.gerar(tmp_path / "saida", pasta)
    _imagem(pasta / "02-diploma.png", (10, 120, 40))
    segunda = carrossel.gerar(tmp_path / "saida", pasta)

    assert primeira != segunda
    assert (tmp_path / "saida" / segunda).is_file()
    assert not (tmp_path / "saida" / primeira).exists(), "a versão antiga é apagada"


def test_geracao_do_perfil_inclui_a_secao_e_o_arquivo(tmp_path, monkeypatch):
    """`perfil.py gerar` monta o carrossel e o README aponta para ele."""
    pytest.importorskip("PIL")
    pasta = tmp_path / "img"
    _imagem(pasta / "01-certificado.png")
    monkeypatch.setenv("PERFIL_IMAGENS", str(pasta))

    assert perfil.main(
        [
            "gerar",
            "--perfil",
            str(PERFIL_EXEMPLO),
            "--saida",
            str(tmp_path / "saida"),
            "--offline",
        ]
    ) == 0

    texto = (tmp_path / "saida" / "README.md").read_text(encoding="utf-8")
    assert "## Certificados e diplomas" in texto
    assert "graficos/certificados-" in texto
    assert list((tmp_path / "saida" / "graficos").glob("certificados-*.svg"))


def test_sem_imagem_a_secao_nao_aparece(tmp_path):
    """Pasta vazia não deixa título órfão no README."""
    assert perfil.main(
        [
            "gerar",
            "--perfil",
            str(PERFIL_EXEMPLO),
            "--saida",
            str(tmp_path),
            "--offline",
        ]
    ) == 0

    texto = (tmp_path / "README.md").read_text(encoding="utf-8")
    assert "Certificados e diplomas" not in texto


def test_pdf_entra_no_carrossel(tmp_path):
    """Diploma em PDF é rasterizado, sem pedir exportação manual."""
    pytest.importorskip("PIL")
    fitz = pytest.importorskip("fitz")

    pasta = tmp_path / "img"
    pasta.mkdir()
    documento = fitz.open()
    pagina = documento.new_page()
    pagina.insert_text((72, 72), "Diploma de teste")
    documento.save(pasta / "01-diploma.pdf")
    documento.close()

    referencia = carrossel.gerar(tmp_path / "saida", pasta)
    svg = (tmp_path / "saida" / referencia).read_text(encoding="utf-8")

    assert referencia.startswith("graficos/certificados-")
    assert "data:image/jpeg;base64," in svg


def test_tempos_da_animacao_sao_crescentes():
    """keyTimes repetido ou fora de ordem faz o navegador ignorar a animação."""
    for total in (2, 3, 22):
        tempos, valores = carrossel._deslize(total)
        assert len(tempos) == len(valores)
        assert tempos == sorted(tempos)
        assert len(set(tempos)) == len(tempos)
        assert tempos[0] == 0.0 and tempos[-1] == 1.0

    for indice in range(4):
        tempos, valores = carrossel._tempos(indice, 4)
        assert len(tempos) == len(valores)
        assert tempos == sorted(tempos)
        assert len(set(tempos)) == len(tempos)
