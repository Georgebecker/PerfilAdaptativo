"""
carrossel.py — transforma as imagens de certificados em um carrossel SVG.

O problema que este arquivo resolve: o README do GitHub não executa JavaScript,
então um carrossel que troca de slide com clique não existe em Markdown. A saída
honesta é um SVG animado: o GitHub exibe SVG como imagem e, dentro dele, a
animação (SMIL) roda sozinha. Por isso o carrossel desliza para os lados com
setas desenhadas — o visual de vitrine —, mas sem prometer clique que o GitHub
não entrega.

Analogia: é um mural que gira sozinho na vitrine da loja. Quem passa vê cada
certificado na sua vez; as setas mostram para onde o mural está indo.

Regras que valem aqui:
- as imagens NUNCA são copiadas para o repositório: `img/` é local e está no
  `.gitignore`. O que sai é o SVG com os pixels embutidos, e só quando a pessoa
  publica de propósito;
- cada imagem entra inteira e centralizada (certificado quadrado, print
  horizontal ou foto 9:16), sem esticar e sem cortar;
- metadados do arquivo (EXIF, GPS, autor do PDF) são descartados na conversão:
  o SVG leva só os pixels;
- a pasta é lida de novo a cada geração, então certificado novo aparece no
  próximo `perfil.py gerar` — não existe passo manual de "atualizar carrossel".
"""

from __future__ import annotations

import base64
import hashlib
import io
import os
import re
from pathlib import Path

from . import modelo

# A raiz vem do próprio arquivo, não do diretório atual: assim funciona mesmo
# quando o comando é chamado de outra pasta.
RAIZ = Path(__file__).resolve().parents[1]
PASTA_PADRAO = RAIZ / "img"
ARQUIVO = "certificados.svg"

# Medidas da peça. 1200 é a largura da coluna do README; a altura deixa uma
# faixa para o título e espaço para as setas não cobrirem a imagem.
LARGURA = 1200
ALTURA = 320
FAIXA_DO_TITULO = 46
MOLDURA = 12
LARGURA_DA_IMAGEM = 1040
ALTURA_DA_IMAGEM = ALTURA - FAIXA_DO_TITULO - 2 * MOLDURA
INTERVALO = 4.0  # segundos que cada slide fica parado
TRANSICAO = 0.6  # segundos do deslize entre um slide e outro
QUALIDADE_DO_JPEG = 82
EXTENSOES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".pdf"}
DPI_DO_PDF = 150

COR_DO_FUNDO_INICIO = "#1a1b27"
COR_DO_FUNDO_FIM = "#3b4261"
COR_DA_MOLDURA = "#414868"
COR_DO_TEXTO = "#e6edf3"
COR_DO_TEXTO_FRACO = "#8b949e"


def pasta_das_imagens() -> Path:
    """
    Devolve a pasta de onde os certificados são lidos.

    Entra: nada.
    Sai: `img/` por padrão, ou o caminho de PERFIL_IMAGENS quando definido.

    A variável de ambiente existe para teste e para quem guarda as imagens em
    outro disco: o gerador não precisa ser editado para apontar para outro lugar.
    """
    return Path(os.getenv("PERFIL_IMAGENS") or PASTA_PADRAO)


def chave_natural(caminho: Path) -> list:
    """
    Ordena 1, 2, 10 como gente espera (e não 1, 10, 2).

    Entra: caminho do arquivo.
    Sai: lista que o sorted() compara, com pedaços numéricos viram inteiros.

    Sem isso, "certificado2" vem depois de "certificado10" e a ordem do
    carrossel fica esquisita sem ninguém entender por quê.
    """
    return [
        int(pedaco) if pedaco.isdigit() else pedaco.casefold()
        for pedaco in re.split(r"(\d+)", caminho.name)
    ]


def _chave_do_documento(caminho: Path) -> str:
    """
    Reduz o nome do arquivo ao "documento" que ele representa.

    Entra: "Diploma.pdf", "Diploma_page-0001.jpg", "Diploma (2).jpg".
    Sai: "diploma" para os três.

    Serve para não mostrar o mesmo certificado várias vezes só porque ele veio
    em PDF e em imagem exportada da mesma página. O sufixo de página e o número
    de cópia do navegador não são documentos diferentes.
    """
    nome = re.sub(r"\s+", " ", caminho.stem.casefold()).strip()
    nome = re.sub(r"\s*\(\d+\)$", "", nome)
    nome = re.sub(r"[_\-\s]?(?:page|pages-to-jpg)[_\-\s]?\d+$", "", nome)
    return nome.strip(" _-")


def listar(pasta: Path | None = None) -> list[Path]:
    """
    Lista as imagens da pasta em ordem natural, sem documento repetido.

    Entra: pasta (padrão: a de pasta_das_imagens()).
    Sai: lista de arquivos com extensão aceita; vazia quando a pasta não existe.

    Quando o mesmo certificado existe em PDF e em imagem, o PDF fica: é a versão
    original, sem recompressão de tela.
    """
    pasta = Path(pasta or pasta_das_imagens())
    if not pasta.is_dir():
        return []

    escolhidos: dict[str, Path] = {}
    for item in sorted(
        (
            arquivo
            for arquivo in pasta.iterdir()
            if arquivo.is_file() and arquivo.suffix.casefold() in EXTENSOES
        ),
        key=chave_natural,
    ):
        chave = _chave_do_documento(item)
        atual = escolhidos.get(chave)
        if atual is None or (
            item.suffix.casefold() == ".pdf" and atual.suffix.casefold() != ".pdf"
        ):
            escolhidos[chave] = item

    return sorted(escolhidos.values(), key=chave_natural)


def _pdf_para_imagem(caminho: Path, pagina: int = 1):
    """
    Rasteriza uma página do PDF e devolve como imagem do Pillow.

    Entra: caminho do PDF e o número da página (1 = primeira).
    Sai: imagem RGB pronta para o mesmo tratamento das fotos.

    Certificado e diploma chegam muitas vezes em PDF. Converter aqui evita
    pedir "exporte como PNG": solta o arquivo e o carrossel se resolve.
    """
    try:
        import fitz  # PyMuPDF
    except ImportError:
        raise modelo.ErroPerfil(
            "para ler PDF no carrossel falta o PyMuPDF: "
            "rode pip install -r requirements.txt"
        ) from None

    from PIL import Image

    with fitz.open(caminho) as documento:
        if pagina < 1 or pagina > documento.page_count:
            raise modelo.ErroPerfil(
                f"{caminho.name} tem {documento.page_count} página(s); "
                f"não existe a página {pagina}."
            )
        desenho = documento[pagina - 1].get_pixmap(dpi=DPI_DO_PDF)
        return Image.frombytes("RGB", (desenho.width, desenho.height), desenho.samples)


def _para_rgb(imagem):
    """Achata transparência sobre fundo escuro e devolve sempre RGB."""
    from PIL import Image

    if imagem.mode == "RGB":
        return imagem
    if imagem.mode in ("RGBA", "LA") or (
        imagem.mode == "P" and "transparency" in imagem.info
    ):
        convertida = imagem.convert("RGBA")
        fundo = Image.new("RGB", convertida.size, (13, 17, 23))
        fundo.paste(convertida, mask=convertida.split()[-1])
        return fundo
    return imagem.convert("RGB")


def preparar(caminho: Path, pagina: int = 1) -> tuple[bytes, int, int]:
    """
    Prepara uma imagem para entrar no SVG.

    Entra: caminho da imagem (ou PDF) e, para PDF, qual página usar.
    Sai: (jpeg_em_bytes, largura, altura).

    A imagem é reduzida com thumbnail(), que só encolhe e mantém a proporção —
    é o que impede distorção. Ao reabrir e salvar como JPEG, EXIF, GPS e demais
    metadados ficam pelo caminho: o SVG leva só os pixels.
    """
    try:
        from PIL import Image, ImageOps
    except ImportError:
        raise modelo.ErroPerfil(
            "para montar o carrossel falta o Pillow: "
            "rode pip install -r requirements.txt"
        ) from None

    if caminho.suffix.casefold() == ".pdf":
        imagem = _para_rgb(_pdf_para_imagem(caminho, pagina))
    else:
        with Image.open(caminho) as aberta:
            if getattr(aberta, "is_animated", False):
                aberta.seek(0)  # GIF/WEBP animado: usa o primeiro quadro
            imagem = _para_rgb(ImageOps.exif_transpose(aberta))

    frente = imagem.copy()
    frente.thumbnail((LARGURA_DA_IMAGEM, ALTURA_DA_IMAGEM), Image.Resampling.LANCZOS)

    buffer = io.BytesIO()
    frente.save(
        buffer, format="JPEG", quality=QUALIDADE_DO_JPEG, optimize=True, progressive=True
    )
    return buffer.getvalue(), frente.width, frente.height


def _tempos(i: int, total: int) -> tuple[list[float], list[float]]:
    """
    Calcula quando o slide i aparece e some.

    Entra: posição do slide (a partir de 0) e total de slides.
    Sai: (keyTimes, valores) prontos para o <animate> de opacidade.

    Serve para o contador "3 / 22" trocar junto com a imagem. keyTimes são
    frações de 0 a 1 do ciclo inteiro e precisam ser estritamente crescentes —
    tempo repetido faz o navegador ignorar a animação inteira.
    """
    duracao = total * INTERVALO
    meio = TRANSICAO / 2
    if i == 0:
        tempos = [0.0, (INTERVALO - meio) / duracao, (INTERVALO + meio) / duracao, 1.0]
        valores = [1.0, 1.0, 0.0, 0.0]
    else:
        tempos = [
            0.0,
            max(0.0, (i * INTERVALO - meio) / duracao),
            min(1.0, (i * INTERVALO + meio) / duracao),
            min(1.0, ((i + 1) * INTERVALO - meio) / duracao),
            min(1.0, ((i + 1) * INTERVALO + meio) / duracao),
            1.0,
        ]
        valores = [0.0, 0.0, 1.0, 1.0, 0.0, 0.0]

    limpos_tempos: list[float] = []
    limpos_valores: list[float] = []
    for tempo, valor in zip(tempos, valores):
        if limpos_tempos and abs(tempo - limpos_tempos[-1]) < 1e-6:
            limpos_valores[-1] = valor
            continue
        limpos_tempos.append(tempo)
        limpos_valores.append(valor)
    return limpos_tempos, limpos_valores


def _deslize(total: int) -> tuple[list[float], list[float]]:
    """
    Calcula o deslocamento horizontal do trilho ao longo do ciclo.

    Entra: total de slides.
    Sai: (keyTimes, deslocamentos em pixels) do animateTransform.

    Cada slide fica parado por INTERVALO e desliza por TRANSICAO. Sem as
    "paradas" (dois keyTimes com o mesmo deslocamento), o trilho andaria o tempo
    todo e ninguém conseguiria ler o certificado.
    """
    duracao = total * INTERVALO
    tempos: list[float] = [0.0]
    valores: list[float] = [0.0]

    for indice in range(total):
        parada = min(1.0, ((indice + 1) * INTERVALO - TRANSICAO) / duracao)
        chegada = min(1.0, ((indice + 1) * INTERVALO) / duracao)
        tempos.append(parada)
        valores.append(-indice * LARGURA)
        tempos.append(chegada)
        # O último passo leva ao slide duplicado no fim do trilho; o ciclo
        # reinicia no 0 e o desenho é idêntico (emenda invisível).
        valores.append(-(indice + 1) * LARGURA)

    return tempos, valores


def _formatar_tempos(tempos: list[float]) -> str:
    """Converte frações em texto com 6 casas, sem zeros à direita."""
    return ";".join(f"{tempo:.6f}".rstrip("0").rstrip(".") for tempo in tempos)


def _corpo_do_slide(
    jpeg: bytes,
    largura: int,
    altura: int,
    deslocamento: float,
    titulo: str = "",
) -> list[str]:
    """Monta as linhas SVG de um slide já posicionado no trilho."""
    from xml.sax.saxutils import escape

    x = (LARGURA - largura) // 2
    y = FAIXA_DO_TITULO + (ALTURA - FAIXA_DO_TITULO - altura) // 2
    imagem = base64.b64encode(jpeg).decode("ascii")
    abertura = [f'<g transform="translate({deslocamento:g} 0)">']
    if titulo:
        abertura.append(f"<title>{escape(titulo)}</title>")
    return abertura + [
        f'<image href="data:image/jpeg;base64,{imagem}" x="{x}" y="{y}" '
        f'width="{largura}" height="{altura}"/>',
        "</g>",
    ]


def _setas() -> list[str]:
    """Desenha as setas de navegação (esquerda e direita)."""
    centro = (FAIXA_DO_TITULO + ALTURA) // 2
    return [
        '<g aria-hidden="true">',
        f'<circle cx="28" cy="{centro}" r="18" fill="#ffffff" fill-opacity="0.10" '
        f'stroke="{COR_DA_MOLDURA}"/>',
        f'<path d="M32 {centro - 7} L25 {centro} L32 {centro + 7}" fill="none" '
        f'stroke="{COR_DO_TEXTO}" stroke-width="2.5" stroke-linecap="round" '
        'stroke-linejoin="round"/>',
        f'<circle cx="{LARGURA - 28}" cy="{centro}" r="18" fill="#ffffff" '
        f'fill-opacity="0.10" stroke="{COR_DA_MOLDURA}"/>',
        f'<path d="M{LARGURA - 32} {centro - 7} L{LARGURA - 25} {centro} '
        f'L{LARGURA - 32} {centro + 7}" fill="none" stroke="{COR_DO_TEXTO}" '
        'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>',
        "</g>",
    ]


def montar_svg(slides: list[tuple[bytes, int, int]], titulos: list[str] | None = None) -> str:
    """
    Monta o SVG do carrossel com as imagens embutidas.

    Entra: lista de (jpeg, largura, altura) e os títulos (nome do arquivo).
    Sai: texto do SVG.

    O trilho tem os slides lado a lado e o primeiro repetido no fim: quando a
    animação chega ao repetido, o ciclo reinicia no 0 sem salto visível.
    """
    total = len(slides)
    duracao = f"{total * INTERVALO:g}s"
    titulos = titulos or [f"Certificado {indice}" for indice in range(1, total + 1)]

    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{LARGURA}" height="{ALTURA}" '
        f'viewBox="0 0 {LARGURA} {ALTURA}" role="img" '
        'aria-label="Carrossel de certificados e diplomas, com navegação para os lados">',
        "<title>Certificados e diplomas</title>",
        "<defs>",
        '<linearGradient id="fundo" x1="0" y1="0" x2="1" y2="0">',
        f'<stop offset="0%" stop-color="{COR_DO_FUNDO_INICIO}"/>',
        f'<stop offset="100%" stop-color="{COR_DO_FUNDO_FIM}"/>',
        "</linearGradient>",
        f'<clipPath id="janela"><rect y="{FAIXA_DO_TITULO}" width="{LARGURA}" '
        f'height="{ALTURA - FAIXA_DO_TITULO}" rx="12"/></clipPath>',
        "</defs>",
        f'<rect width="{LARGURA}" height="{ALTURA}" rx="16" fill="url(#fundo)"/>',
        f'<rect x="0.5" y="0.5" width="{LARGURA - 1}" height="{ALTURA - 1}" rx="16" '
        f'fill="none" stroke="{COR_DA_MOLDURA}"/>',
        f'<text x="24" y="30" fill="{COR_DO_TEXTO_FRACO}" font-size="15" '
        f'font-family="Segoe UI, Helvetica, Arial, sans-serif">'
        "Certificados e diplomas</text>",
        '<g clip-path="url(#janela)">',
    ]

    if total > 1:
        tempos, valores = _deslize(total)
        partes.append(
            f'<g><animateTransform attributeName="transform" type="translate" '
            f'dur="{duracao}" repeatCount="indefinite" calcMode="linear" '
            f'keyTimes="{_formatar_tempos(tempos)}" '
            f'values="{";".join(f"{valor:g} 0" for valor in valores)}"/>'
        )

    for indice, (jpeg, largura, altura) in enumerate(slides):
        partes.extend(
            _corpo_do_slide(jpeg, largura, altura, indice * LARGURA, titulos[indice])
        )

    if total > 1:
        # Cópia do primeiro slide no fim do trilho: a emenda do ciclo fica
        # invisível, porque o último quadro é igual ao primeiro.
        jpeg, largura, altura = slides[0]
        partes.extend(_corpo_do_slide(jpeg, largura, altura, total * LARGURA, titulos[0]))
        partes.append("</g>")

    partes.append("</g>")

    if total > 1:
        partes.extend(_setas())
        for indice in range(total):
            tempos, valores = _tempos(indice, total)
            partes.append(
                f'<text x="{LARGURA - 28}" y="{ALTURA - 10}" text-anchor="end" '
                f'opacity="{1 if indice == 0 else 0}" fill="{COR_DO_TEXTO_FRACO}" '
                'font-size="13" font-family="Segoe UI, Helvetica, Arial, sans-serif">'
                f"{indice + 1} / {total}"
                f'<animate attributeName="opacity" dur="{duracao}" '
                f'repeatCount="indefinite" keyTimes="{_formatar_tempos(tempos)}" '
                f'values="{";".join(f"{valor:g}" for valor in valores)}"/>'
                "</text>"
            )

    partes.extend(["</svg>", ""])
    return "\n".join(partes)


def gerar(pasta_saida: Path, pasta_imagens: Path | None = None) -> str:
    """
    Gera o carrossel na pasta de saída e devolve o caminho para o README.

    Entra: pasta de saída (onde fica graficos/) e, opcional, a pasta de imagens.
    Sai: "graficos/certificados-<hash>.svg", ou "" quando não há imagem.

    O hash no nome vence o cache do proxy do GitHub: com o mesmo caminho, a
    página continuaria mostrando a versão antiga por horas. Caminho novo =
    conteúdo novo.
    """
    pasta_imagens = Path(pasta_imagens or pasta_das_imagens())
    imagens = listar(pasta_imagens)
    pasta_dos_graficos = Path(pasta_saida) / "graficos"

    if not imagens:
        _limpar_antigos(pasta_dos_graficos)
        return ""

    slides = [preparar(caminho) for caminho in imagens]
    titulos = [caminho.stem for caminho in imagens]
    conteudo = montar_svg(slides, titulos)

    versao = hashlib.sha256(conteudo.encode("utf-8")).hexdigest()[:8]
    destino = pasta_dos_graficos / f"certificados-{versao}.svg"
    pasta_dos_graficos.mkdir(parents=True, exist_ok=True)

    for antigo in pasta_dos_graficos.glob("certificados*.svg"):
        if antigo.name != destino.name:
            antigo.unlink()

    destino.write_text(conteudo, encoding="utf-8")
    return f"graficos/{destino.name}"


def _limpar_antigos(pasta_dos_graficos: Path) -> None:
    """Apaga o carrossel anterior quando a pasta de imagens ficou vazia."""
    if not pasta_dos_graficos.is_dir():
        return
    for antigo in pasta_dos_graficos.glob("certificados*.svg"):
        antigo.unlink()
