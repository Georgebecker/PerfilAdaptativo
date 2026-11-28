"""
Testes do mascaramento de e-mail e telefone no README.

O que se prova aqui:
1. `mailto:` e `tel:` viram convite para clicar, e o endereço sai do texto;
2. o link continua funcionando (o endereço permanece no href);
3. a decisão olha a URL, não o rótulo (link normal com rótulo de e-mail também é
   mascarado);
4. a geração de verdade não imprime o endereço como texto legível.

Nenhum teste toca a rede: todos usam `--offline`.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import perfil  # noqa: E402
from perfil_adaptativo import render  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
PERFIL_EXEMPLO = RAIZ / "examples" / "perfil.exemplo.yaml"
ENDERECO = "contato@ana-exemplo.example.com"


def test_email_vira_convite_e_o_endereco_sai_do_texto():
    """O texto mostrado não contém o endereço; o href contém."""
    item = render.mascarar_contato({"rotulo": ENDERECO, "url": f"mailto:{ENDERECO}"})

    assert item["rotulo"] == "E-mail"
    assert ENDERECO not in item["texto"]
    assert item["texto"] == "E-mail — clique para escrever"
    assert item["url"] == f"mailto:{ENDERECO}"


def test_telefone_vira_convite():
    """`tel:` segue a mesma regra do e-mail."""
    item = render.mascarar_contato({"rotulo": "WhatsApp", "url": "tel:+5548999999999"})

    assert item["rotulo"] == "Telefone"
    assert "9999" not in item["texto"]
    assert item["url"] == "tel:+5548999999999"


def test_link_normal_com_rotulo_de_email_tambem_e_mascarado():
    """Rótulo com cara de e-mail não escapa, e o texto não promete e-mail."""
    item = render.mascarar_contato({"rotulo": ENDERECO, "url": "https://ana-exemplo.example.com/contato"})

    assert item["rotulo"] == "Contato"
    assert ENDERECO not in item["texto"]
    assert item["texto"] == "https://ana-exemplo.example.com/contato"


def test_link_comum_continua_mostrando_a_url():
    """Link normal não é tocado: o texto é a própria URL."""
    item = render.mascarar_contato({"rotulo": "Blog", "url": "https://ana-exemplo.example.com/blog"})

    assert item["rotulo"] == "Blog"
    assert item["texto"] == "https://ana-exemplo.example.com/blog"


def test_site_vira_www_clicavel(tmp_path):
    """O site principal aparece como 'www' (clique), nunca como URL legível."""
    codigo = perfil.main(
        [
            "gerar",
            "--perfil",
            str(PERFIL_EXEMPLO),
            "--saida",
            str(tmp_path),
            "--offline",
        ]
    )

    assert codigo == 0
    texto = (tmp_path / "README.md").read_text(encoding="utf-8")

    assert "- Site: [www](https://ana-exemplo.example.com)" in texto
    assert "<https://ana-exemplo.example.com>" not in texto


def test_readme_gerado_nao_mostra_o_email_como_texto(tmp_path):
    """Na geração de verdade, o endereço só aparece dentro do href `mailto:`."""
    fonte = PERFIL_EXEMPLO.read_text(encoding="utf-8")
    fonte = fonte.replace(
        "  - rotulo: Blog\n    url: https://ana-exemplo.example.com/blog\n",
        "  - rotulo: Blog\n    url: https://ana-exemplo.example.com/blog\n"
        f"  - rotulo: {ENDERECO}\n    url: mailto:{ENDERECO}\n",
    )
    perfil_teste = tmp_path / "perfil.yaml"
    perfil_teste.write_text(fonte, encoding="utf-8")

    codigo = perfil.main(
        [
            "gerar",
            "--perfil",
            str(perfil_teste),
            "--saida",
            str(tmp_path / "saidas"),
            "--offline",
        ]
    )

    assert codigo == 0
    texto = (tmp_path / "saidas" / "README.md").read_text(encoding="utf-8")

    assert "clique para escrever" in texto
    assert f"](mailto:{ENDERECO})" in texto
    # O endereço aparece apenas nos hrefs: uma vez por link, nunca como texto solto.
    assert texto.count(ENDERECO) == texto.count(f"mailto:{ENDERECO}")
