"""
backup.py — guarda uma cópia do README em uso ANTES de qualquer alteração.

O problema que este arquivo resolve: gerar de novo sobrescreve o README que a
pessoa já tinha. Se a geração der errado, se o dado vier torto ou se ela só quiser
voltar atrás, o texto anterior não existe mais — e não há "desfazer" no disco.

A analogia é o rascunho na gaveta: antes de reescrever a redação, você guarda a
versão anterior. Se a nova ficar pior, a antiga está ali.

Como funciona, em uma frase: copia `<arquivo>` para
`backups/<usuario>/<arquivo>_<usuario>_<AAAA-MM-DD_HHMMSS>.<ext>` e devolve o
caminho da cópia. Se o arquivo não existe (primeira geração), não faz nada e
devolve None — não há o que preservar.

Regras que valem aqui:
- o arquivo original NUNCA é apagado nem alterado, só lido;
- dois backups no mesmo segundo não se sobrescrevem (ganham `-2`, `-3`...);
- o nome do usuário entra no nome do arquivo, para a cópia se identificar mesmo
  se for movida de pasta;
- nada de senha, token ou chave: o backup copia exatamente o que já estava no
  arquivo, e a barreira de segredos continua valendo para o que é publicado.

Uso pela linha de comando:

    python backup.py                       # salva o README de saidas/
    python backup.py --arquivo outro.md    # salva um arquivo específico
    python backup.py --listar              # mostra os backups do usuário

E o gerador chama `fazer()` sozinho antes de gravar — o backup não é um passo que
alguém precisa lembrar de rodar.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

from perfil_adaptativo import modelo

# A raiz vem do próprio arquivo (e não do diretório atual): o comando funciona
# mesmo quando é chamado de outra pasta.
RAIZ = Path(__file__).resolve().parent
PASTA_PADRAO = RAIZ / "backups"
PERFIL_PADRAO = RAIZ / "data" / "processed" / "perfil.yaml"
README_PADRAO = RAIZ / "saidas" / "README.md"
CARIMBO = "%Y-%m-%d_%H%M%S"
USUARIO_DESCONHECIDO = "sem-perfil"


def usuario_seguro(texto: str) -> str:
    """
    Transforma o nome do usuário num pedaço de nome de arquivo que não quebra.

    Entra: "Ana Exemplo", "ana-exemplo" ou qualquer texto do perfil.
    Sai: "ana-exemplo" (minúsculo, sem acento, sem espaço, sem barra).

    O motivo é prático: barra vira pasta, dois-pontos não existe no Windows e
    acento depende da codificação do sistema. O nome aqui é etiqueta de gaveta,
    não identidade — o nome de verdade continua no perfil.
    """
    sem_acento = (
        str(texto)
        .strip()
        .lower()
        .replace("á", "a").replace("à", "a").replace("ã", "a").replace("â", "a")
        .replace("é", "e").replace("ê", "e")
        .replace("í", "i")
        .replace("ó", "o").replace("ô", "o").replace("õ", "o")
        .replace("ú", "u").replace("ü", "u")
        .replace("ç", "c")
    )
    limpo = re.sub(r"[^a-z0-9._-]+", "-", sem_acento).strip("-._")
    return limpo or USUARIO_DESCONHECIDO


def nome_do_usuario(caminho_do_perfil: Path | None = None) -> str:
    """
    Lê o perfil local e devolve o nome do usuário em formato de arquivo.

    Entra: caminho do perfil YAML (padrão: data/processed/perfil.yaml).
    Sai: "ana-exemplo" (usa o usuário do GitHub; cai no nome; cai em
         "sem-perfil" quando nada existe).

    Prefere o usuário do GitHub porque é ele que identifica a conta de verdade —
    o nome completo pode ter espaço, acento e mudar de grafia.
    """
    caminho = Path(caminho_do_perfil or PERFIL_PADRAO)
    if not caminho.exists():
        return USUARIO_DESCONHECIDO
    try:
        perfil = modelo.carregar(caminho)
    except Exception:
        # Perfil quebrado não pode impedir o backup: o que está em disco é mais
        # valioso que o dado que não lê.
        return USUARIO_DESCONHECIDO
    return usuario_seguro(perfil.github or perfil.nome)


def fazer(origem: Path, usuario: str, pasta: Path | None = None) -> Path | None:
    """
    Copia o arquivo para a pasta de backups, com data e nome do usuário.

    Entra: caminho do arquivo em uso, nome do usuário e pasta de backups.
    Sai: caminho da cópia criada, ou None quando o arquivo ainda não existe.

    O conteúdo é copiado byte a byte (sem reescrever, sem "limpar"): backup que
    muda o texto não serve para comparar depois.
    """
    origem = Path(origem)
    if not origem.is_file():
        return None

    destino_dir = Path(pasta or PASTA_PADRAO) / usuario_seguro(usuario)
    destino_dir.mkdir(parents=True, exist_ok=True)

    carimbo = datetime.now().strftime(CARIMBO)
    sufixo = origem.suffix or ".md"
    destino = destino_dir / f"{origem.stem}_{usuario_seguro(usuario)}_{carimbo}{sufixo}"

    # Duas gerações no mesmo segundo (script, teste) não podem comer uma à outra.
    contador = 2
    while destino.exists():
        destino = destino_dir / f"{origem.stem}_{usuario_seguro(usuario)}_{carimbo}-{contador}{sufixo}"
        contador += 1

    shutil.copy2(origem, destino)
    return destino


def listar(usuario: str, pasta: Path | None = None) -> list[Path]:
    """
    Lista os backups do usuário, do mais antigo para o mais novo.

    Entra: nome do usuário e pasta de backups.
    Sai: lista de caminhos (vazia quando ainda não há backup).
    """
    destino_dir = Path(pasta or PASTA_PADRAO) / usuario_seguro(usuario)
    if not destino_dir.is_dir():
        return []
    return sorted(caminho for caminho in destino_dir.glob("*") if caminho.is_file())


def main(argv: list[str] | None = None) -> int:
    """
    Interface de linha de comando do backup.

    Entra: lista de argumentos (padrão: os do terminal).
    Sai: 0 quando fez (ou quando não havia nada para copiar), 1 em erro de caminho.
    """
    parser = argparse.ArgumentParser(
        prog="backup.py",
        description="Salva uma cópia do README em uso antes de sobrescrevê-lo.",
    )
    parser.add_argument(
        "--arquivo",
        default=str(README_PADRAO),
        help="arquivo a preservar (padrão: saidas/README.md)",
    )
    parser.add_argument(
        "--perfil",
        default=str(PERFIL_PADRAO),
        help="perfil usado para descobrir o nome do usuário",
    )
    parser.add_argument(
        "--pasta",
        default=str(PASTA_PADRAO),
        help="pasta onde os backups ficam (padrão: backups/)",
    )
    parser.add_argument(
        "--usuario",
        default="",
        help="força o nome do usuário no arquivo (sobrepõe o perfil)",
    )
    parser.add_argument(
        "--listar",
        action="store_true",
        help="só lista os backups existentes, sem copiar nada",
    )
    argumentos = parser.parse_args(argv)

    usuario = argumentos.usuario.strip() or nome_do_usuario(Path(argumentos.perfil))

    if argumentos.listar:
        copias = listar(usuario, Path(argumentos.pasta))
        if not copias:
            print(f"nenhum backup de '{usuario}' em {argumentos.pasta}")
            return 0
        for copia in copias:
            print(copia)
        return 0

    origem = Path(argumentos.arquivo)
    copia = fazer(origem, usuario, Path(argumentos.pasta))
    if copia is None:
        print(f"nada para copiar: {origem} ainda não existe (primeira geração)")
        return 0
    print(f"backup: {origem} -> {copia}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
