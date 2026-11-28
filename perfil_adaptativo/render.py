"""
render.py — monta o Markdown do README a partir do perfil de qualquer pessoa.

O problema que este arquivo resolve: o texto do perfil não pode ser escrito para
uma pessoa específica. Aqui o Python entrega ao template (Jinja2) tudo já
mastigado — nome, bio, linhas da tabela, badges — e o template só decide ONDE
cada coisa aparece. Regra de negócio fica no Python; o texto não pensa.

Analogia: o Python é a cozinha (decide o que vai no prato) e o template é o
prato (arruma o que recebeu). Se a cozinha decidisse no prato, cada mudança de
regra exigiria mexer no texto — e uma delas sempre escaparia.

Nada é inventado: campo vazio vira "não declarado" e seção sem dado simplesmente
não aparece. README de portfólio com link inventado é pior que README curto.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import re
from typing import Any
from urllib.parse import urlparse

import generate

from . import analise, estatisticas, modelo, templates_visuais

# Estilo das badges: o padrão é discreto (flat-square) e o "forte" usa o formato
# largo com cores saturadas, pensado para os templates escuro e animado.
ESTILO_PADRAO = "padrao"
ESTILO_FORTE = "forte"

PALETA_FORTE = ("7B2FF7", "00A3FF", "E0007A", "0F9D58", "D97706", "C12127")

# Badges conhecidas: rótulo técnico -> (texto do badge, cor hexadecimal, logo).
# Só entram tecnologias cujo badge a pessoa reconhece de imediato; o resto usa a
# paleta abaixo, com cor estável derivada do nome.
BADGES_CONHECIDAS: dict[str, tuple[str, str, str]] = {
    "python": ("Python", "3776AB", "python"),
    "fastapi": ("FastAPI", "009688", "fastapi"),
    "flask": ("Flask", "000000", "flask"),
    "sql": ("SQL", "4479A1", "postgresql"),
    "sqlite": ("SQLite", "003B57", "sqlite"),
    "postgresql": ("PostgreSQL", "4169E1", "postgresql"),
    "mysql": ("MySQL", "4479A1", "mysql"),
    "pandas": ("pandas", "150458", "pandas"),
    "numpy": ("NumPy", "013243", "numpy"),
    "jupyter": ("Jupyter", "F37626", "jupyter"),
    "dados": ("Dados", "2F74C0", ""),
    "etl": ("ETL", "6E4B9E", ""),
    "javascript": ("JavaScript", "F7DF1E", "javascript"),
    "typescript": ("TypeScript", "3178C6", "typescript"),
    "node.js": ("Node.js", "339933", "nodedotjs"),
    "node": ("Node.js", "339933", "nodedotjs"),
    "react": ("React", "61DAFB", "react"),
    "html": ("HTML", "E34F26", "html5"),
    "css": ("CSS", "1572B6", "css"),
    "front-end": ("Front-end", "B45CD6", ""),
    "php": ("PHP", "777BB4", "php"),
    "wordpress": ("WordPress", "21759B", "wordpress"),
    "git": ("Git", "F05032", "git"),
    "github actions": ("GitHub Actions", "2088FF", "githubactions"),
    "docker": ("Docker", "2496ED", "docker"),
    "playwright": ("Playwright", "2EAD33", ""),
    "telegram": ("Telegram", "26A5E4", "telegram"),
    "api": ("API", "009688", ""),
    "llm": ("LLM", "6E4B9E", ""),
    "agentes": ("Agentes", "7B4BD6", ""),
    "ollama": ("Ollama", "000000", ""),
    "deepseek": ("DeepSeek", "4D6BFE", ""),
    "gemini": ("Gemini", "8E75B2", "googlegemini"),
    "openai": ("OpenAI", "412991", ""),
    "chrome extension": ("Chrome Extension", "4285F4", "googlechrome"),
    "rust": ("Rust", "000000", "rust"),
    "go": ("Go", "00ADD8", "go"),
    "java": ("Java", "ED8B00", ""),
    "c#": ("C#", "512BD4", ""),
    ".net": (".NET", "512BD4", "dotnet"),
    "linux": ("Linux", "FCC624", "linux"),
    "bash": ("Bash", "4EAA25", "gnubash"),
    "powershell": ("PowerShell", "5391FE", ""),
    # --- nuvem, infraestrutura e automação ---
    "kubernetes": ("Kubernetes", "326CE5", "kubernetes"),
    "aws": ("AWS", "232F3E", ""),
    "azure": ("Azure", "0078D4", ""),
    "gcp": ("Google Cloud", "4285F4", "googlecloud"),
    "google cloud": ("Google Cloud", "4285F4", "googlecloud"),
    "terraform": ("Terraform", "7B42BC", "terraform"),
    "ansible": ("Ansible", "EE0000", "ansible"),
    "jenkins": ("Jenkins", "D24939", "jenkins"),
    "nginx": ("Nginx", "009639", "nginx"),
    "vercel": ("Vercel", "000000", "vercel"),
    "netlify": ("Netlify", "00C7B7", "netlify"),
    "heroku": ("Heroku", "430098", ""),
    "cloudflare": ("Cloudflare", "F38020", "cloudflare"),
    "firebase": ("Firebase", "FFCA28", ""),
    "supabase": ("Supabase", "3FCF8E", "supabase"),
    # --- back-end, front-end e linguagens ---
    "django": ("Django", "092E20", "django"),
    "ruby": ("Ruby", "CC342D", "ruby"),
    "rails": ("Rails", "CC0000", "rubyonrails"),
    "kotlin": ("Kotlin", "7F52FF", "kotlin"),
    "swift": ("Swift", "F05138", "swift"),
    "dart": ("Dart", "0175C2", "dart"),
    "flutter": ("Flutter", "02569B", "flutter"),
    "vue": ("Vue", "4FC08D", "vuedotjs"),
    "angular": ("Angular", "DD0031", "angular"),
    "svelte": ("Svelte", "FF3E00", "svelte"),
    "next.js": ("Next.js", "000000", "nextdotjs"),
    "tailwind": ("Tailwind", "06B6D4", "tailwindcss"),
    "bootstrap": ("Bootstrap", "7952B3", "bootstrap"),
    "sass": ("Sass", "CC6699", "sass"),
    "graphql": ("GraphQL", "E10098", "graphql"),
    "r": ("R", "276DC3", "r"),
    "matlab": ("MATLAB", "0076A8", ""),
    "scala": ("Scala", "DC322F", "scala"),
    "elixir": ("Elixir", "4B275F", "elixir"),
    "haskell": ("Haskell", "5D4F85", "haskell"),
    "lua": ("Lua", "2C2D72", "lua"),
    "perl": ("Perl", "39457E", "perl"),
    # --- dados, banco e mensageria ---
    "mongodb": ("MongoDB", "47A248", "mongodb"),
    "redis": ("Redis", "DC382D", "redis"),
    "elasticsearch": ("Elasticsearch", "005571", "elasticsearch"),
    "kafka": ("Kafka", "231F20", "apachekafka"),
    "rabbitmq": ("RabbitMQ", "FF6600", "rabbitmq"),
    "spark": ("Spark", "E25A1C", "apachespark"),
    "hadoop": ("Hadoop", "66CCFF", "apachehadoop"),
    "airflow": ("Airflow", "017CEE", "apacheairflow"),
    "dbt": ("dbt", "FF694B", ""),
    "snowflake": ("Snowflake", "29B5E8", "snowflake"),
    "power bi": ("Power BI", "F2C811", ""),
    "tableau": ("Tableau", "E97627", ""),
    "excel": ("Excel", "217346", ""),
    "google sheets": ("Google Sheets", "34A853", "googlesheets"),
    "looker": ("Looker", "4285F4", "looker"),
    "metabase": ("Metabase", "509EE3", "metabase"),
    # --- IA e ciência de dados ---
    "tensorflow": ("TensorFlow", "FF6F00", "tensorflow"),
    "pytorch": ("PyTorch", "EE4C2C", "pytorch"),
    "scikit-learn": ("scikit-learn", "F7931E", "scikitlearn"),
    "sklearn": ("scikit-learn", "F7931E", "scikitlearn"),
    "keras": ("Keras", "D00000", "keras"),
    "opencv": ("OpenCV", "5C3EE8", "opencv"),
    "hugging face": ("Hugging Face", "FFD21E", ""),
    "langchain": ("LangChain", "1C3C3C", "langchain"),
    "streamlit": ("Streamlit", "FF4B4B", "streamlit"),
    "colab": ("Google Colab", "F9AB00", "googlecolab"),
    # --- ferramentas de trabalho ---
    "gitlab": ("GitLab", "FC6D26", "gitlab"),
    "bitbucket": ("Bitbucket", "0052CC", "bitbucket"),
    "jira": ("Jira", "0052CC", "jira"),
    "notion": ("Notion", "000000", "notion"),
    "trello": ("Trello", "0052CC", "trello"),
    "slack": ("Slack", "4A154B", ""),
    "discord": ("Discord", "5865F2", "discord"),
    "microsoft teams": ("Teams", "6264A7", ""),
    "figma": ("Figma", "F24E1E", "figma"),
    "canva": ("Canva", "00C4CC", ""),
    "photoshop": ("Photoshop", "31A8FF", ""),
    "markdown": ("Markdown", "000000", "markdown"),
    "latex": ("LaTeX", "008080", "latex"),
    "arduino": ("Arduino", "00979D", "arduino"),
    "raspberry pi": ("Raspberry Pi", "A22846", "raspberrypi"),
    "unity": ("Unity", "000000", "unity"),
    "blender": ("Blender", "F5792A", "blender"),
    "grafana": ("Grafana", "F46800", "grafana"),
    "prometheus": ("Prometheus", "E6522C", "prometheus"),
    "vscode": ("VS Code", "007ACC", ""),
    "vim": ("Vim", "019733", "vim"),
    "ubuntu": ("Ubuntu", "E95420", "ubuntu"),
    "debian": ("Debian", "A81D33", "debian"),
    "windows": ("Windows", "0078D6", ""),
}

# Paleta de reserva: cores estáveis para tecnologia sem badge conhecida. A cor é
# escolhida pelo nome, então o mesmo "Excel" aparece sempre com a mesma cor —
# diferente de sortear cor a cada geração, que deixaria o README instável.
PALETA_RESERVA = (
    "3776AB",
    "009688",
    "2F74C0",
    "6E4B9E",
    "C12127",
    "B45CD6",
    "0B7285",
    "8E44AD",
)

LIMITE_BADGES = 6

# Contato em texto puro é colhido por robô de spam. No README, e-mail e telefone
# aparecem como convite para clicar ("clique para escrever"); o valor real fica
# só no href do link, que o raspador não copia como texto.
ROTULO_DE_EMAIL = "E-mail"
ROTULO_DE_TELEFONE = "Telefone"
ROTULO_DE_CONTATO = "Contato"
TEXTO_DE_EMAIL = "clique para escrever"
TEXTO_DE_TELEFONE = "clique para falar"

_PADRAO_DE_EMAIL = re.compile(r"[^@\s/]+@[^@\s/]+\.[A-Za-z]{2,}")


def mascarar_contato(link: dict[str, str]) -> dict[str, str]:
    """
    Esconde e-mail e telefone do texto visível, sem quebrar o link.

    Entra: um item de `links` do perfil ({"rotulo", "url"}).
    Sai: o mesmo item com a chave extra `texto` (o que o template imprime) e com
         o rótulo trocado quando ele trazia o próprio dado.

    Por que mascarar: endereço em texto puro é colhido por raspador. Markdown não
    tem JavaScript, então "revelar ao clicar" é o link — a tela mostra "clique
    para escrever" e o clique abre o cliente de e-mail já endereçado. O endereço
    continua no arquivo (é o href); o que desaparece é o texto legível de graça.

    A decisão principal olha a URL, não o rótulo: link `mailto:` com rótulo
    "Fale comigo" continua sendo e-mail. Quando é o rótulo que traz um endereço
    (e a URL é um site qualquer), o rótulo vira "Contato" — mas o texto continua
    sendo a URL, porque prometer "clique para escrever" num link que abre um site
    seria mentira.
    """
    rotulo = str(link.get("rotulo") or "").strip()
    url = str(link.get("url") or "").strip()
    minusculo = url.casefold()

    if minusculo.startswith("mailto:") or _PADRAO_DE_EMAIL.search(url):
        return {"rotulo": ROTULO_DE_EMAIL, "url": url, "texto": f"{ROTULO_DE_EMAIL} — {TEXTO_DE_EMAIL}"}

    if minusculo.startswith("tel:") or minusculo.startswith("whatsapp:"):
        return {
            "rotulo": ROTULO_DE_TELEFONE,
            "url": url,
            "texto": f"{ROTULO_DE_TELEFONE} — {TEXTO_DE_TELEFONE}",
        }

    if _PADRAO_DE_EMAIL.search(rotulo):
        return {"rotulo": ROTULO_DE_CONTATO, "url": url, "texto": url}

    return {"rotulo": rotulo, "url": url, "texto": url}


def _escapar_badge(texto: str) -> str:
    """
    Prepara o texto para o endereço do shields.io.

    Entra: rótulo humano ("Node.js", "C#").
    Sai: texto no formato que o serviço de badges entende.

    O shields.io usa hífen como separador de campos e sublinhado como espaço, por
    isso "C++" e "C#" precisam de tradução — é o mesmo cuidado de escapar "&" numa
    URL de busca.
    """
    return texto.replace("-", "--").replace("_", "__").replace(" ", "_")


def badges_da_stack(stack: list[str], estilo: str = ESTILO_PADRAO) -> list[dict[str, str]]:
    """
    Cria as badges (selos visuais) do topo do README a partir da stack.

    Entra: lista consolidada de tecnologias, na ordem de aparição, e o estilo
           ("padrao" discreto ou "forte" largo e colorido).
    Sai: lista de {"rotulo", "url"} com no máximo LIMITE_BADGES itens.

    O limite existe porque README com vinte selos deixa de informar e vira
    enfeite; seis já contam a história da stack.

    A cor do estilo forte é derivada do nome (e não sorteada), para o perfil
    manter a mesma cara em toda geração — cor que muda a cada rodada parece
    defeito.
    """
    resultado: list[dict[str, str]] = []
    for indice, tecnologia in enumerate(stack[:LIMITE_BADGES]):
        chave = tecnologia.casefold()
        texto = _escapar_badge(tecnologia)
        logo = ""

        if chave in BADGES_CONHECIDAS:
            rotulo, cor, logo = BADGES_CONHECIDAS[chave]
            texto = _escapar_badge(rotulo)

        if estilo == ESTILO_FORTE:
            cor = PALETA_FORTE[indice % len(PALETA_FORTE)]
            url = f"https://img.shields.io/badge/{texto}-{cor}?style=for-the-badge"
        else:
            if chave not in BADGES_CONHECIDAS:
                cor = PALETA_RESERVA[sum(ord(letra) for letra in tecnologia) % len(PALETA_RESERVA)]
            url = f"https://img.shields.io/badge/{texto}-{cor}?style=flat-square"

        if logo:
            url += f"&logo={logo}&logoColor=white"

        resultado.append({"rotulo": tecnologia, "url": url})
    return resultado


# Redes e serviços reconhecidos pelo domínio do link. Cada linha é
# (rótulo, cor da marca, logo do Simple Icons). Quem não está aqui não some:
# ganha um selo neutro com o rótulo que a pessoa escreveu — inventar marca para
# link desconhecido seria pior que não ter logo.
BADGES_SOCIAIS: dict[str, tuple[str, str, str]] = {
    "github.com": ("GitHub", "181717", "github"),
    "linkedin.com": ("LinkedIn", "0A66C2", ""),
    "instagram.com": ("Instagram", "E4405F", "instagram"),
    "facebook.com": ("Facebook", "0866FF", "facebook"),
    "tiktok.com": ("TikTok", "000000", "tiktok"),
    "youtube.com": ("YouTube", "FF0000", "youtube"),
    "youtu.be": ("YouTube", "FF0000", "youtube"),
    "x.com": ("X", "000000", "x"),
    "twitter.com": ("X", "000000", "x"),
    "threads.net": ("Threads", "000000", "threads"),
    "t.me": ("Telegram", "26A5E4", "telegram"),
    "telegram.me": ("Telegram", "26A5E4", "telegram"),
    "discord.com": ("Discord", "5865F2", "discord"),
    "discord.gg": ("Discord", "5865F2", "discord"),
    "wa.me": ("WhatsApp", "25D366", "whatsapp"),
    "whatsapp.com": ("WhatsApp", "25D366", "whatsapp"),
    "medium.com": ("Medium", "000000", "medium"),
    "dev.to": ("DEV", "000000", "devdotto"),
    "stackoverflow.com": ("Stack Overflow", "F58025", "stackoverflow"),
    "behance.net": ("Behance", "1769FF", "behance"),
    "dribbble.com": ("Dribbble", "EA4C89", "dribbble"),
    "figma.com": ("Figma", "F24E1E", "figma"),
    "gitlab.com": ("GitLab", "FC6D26", "gitlab"),
    "bitbucket.org": ("Bitbucket", "0052CC", "bitbucket"),
    "twitch.tv": ("Twitch", "9146FF", "twitch"),
    "bsky.app": ("Bluesky", "0285FF", "bluesky"),
    "mastodon.social": ("Mastodon", "6364FF", "mastodon"),
}

# Teto de selos de identidade: acima disso o topo do README vira parede de
# imagem e o leitor deixa de ver nome e bio.
LIMITE_ESCUDOS = 8


def _dominio(url: str) -> str:
    """
    Extrai o domínio de uma URL, sem "www." e em minúsculas.

    Entra: "https://www.linkedin.com/in/ana" ou "linkedin.com".
    Sai: "linkedin.com"; "" quando não há domínio reconhecível.

    É o domínio (e não o rótulo) que decide o selo: link "Meu perfil" com URL
    do LinkedIn continua sendo LinkedIn.
    """
    endereco = url.strip()
    if "://" not in endereco and "@" not in endereco:
        endereco = f"https://{endereco}"
    try:
        host = urlparse(endereco).netloc.casefold()
    except ValueError:
        return ""
    return host[4:] if host.startswith("www.") else host


def _url_de_badge(
    rotulo: str,
    mensagem: str,
    cor: str,
    logo: str,
    estilo: str = ESTILO_PADRAO,
) -> str:
    """
    Monta o endereço de um selo do shields.io.

    Entra: rótulo, mensagem opcional, cor hexadecimal, logo e estilo.
    Sai: URL do selo.

    A mensagem vazia gera selo de um campo só ("LinkedIn"), que é o formato
    certo para rede social; tecnologia sem dado extra também usa um campo.
    """
    texto = _escapar_badge(rotulo)
    if mensagem:
        texto = f"{texto}-{_escapar_badge(mensagem)}"
    formato = "for-the-badge" if estilo == ESTILO_FORTE else "flat-square"
    url = f"https://img.shields.io/badge/{texto}-{cor}?style={formato}"
    if logo:
        url += f"&logo={logo}&logoColor=white"
    return url


def escudos_dos_links(
    links: list[dict[str, str]],
    github: str = "",
    site: str = "",
) -> list[dict[str, str]]:
    """
    Transforma os links do perfil em selos clicáveis (ícone + marca).

    Entra: links do perfil, usuário do GitHub e site.
    Sai: até LIMITE_ESCUDOS itens {"rotulo", "url", "href"} — `url` é a imagem do
         selo e `href` é para onde o clique leva.

    Por que clicável: selo que não leva a lugar nenhum é enfeite. O href mantém
    a privacidade do e-mail (o endereço não vira texto, mas o clique abre o
    cliente de e-mail) e o do telefone (abre o discador).

    Repetição é descartada: dois links para o mesmo perfil não geram dois selos
    iguais. GitHub e site entram primeiro porque identificam a pessoa; a ordem
    dos links do perfil é mantida no resto.
    """
    escudos: list[dict[str, str]] = []
    chaves: set[tuple[str, str]] = set()
    dominios: set[str] = set()

    def adicionar(rotulo: str, href: str, cor: str, logo: str, mensagem: str = "") -> None:
        chave = (rotulo.casefold(), href.casefold())
        if not href or chave in chaves:
            return
        chaves.add(chave)
        escudos.append(
            {"rotulo": rotulo, "url": _url_de_badge(rotulo, mensagem, cor, logo), "href": href}
        )

    if github.strip():
        adicionar("GitHub", f"https://github.com/{github.strip()}", "181717", "github")

    for link in links:
        href = str(link.get("url") or "").strip()
        rotulo = str(link.get("rotulo") or "").strip()
        minusculo = href.casefold()
        dominio = _dominio(href)

        if minusculo.startswith("mailto:") or _PADRAO_DE_EMAIL.search(href):
            adicionar(ROTULO_DE_EMAIL, href, "EA4335", "gmail", TEXTO_DE_EMAIL)
            continue

        if minusculo.startswith("tel:"):
            adicionar(ROTULO_DE_TELEFONE, href, "25D366", "", TEXTO_DE_TELEFONE)
            continue

        if minusculo.startswith("whatsapp:"):
            adicionar(ROTULO_DE_TELEFONE, href, "25D366", "whatsapp", TEXTO_DE_TELEFONE)
            continue

        if dominio in BADGES_SOCIAIS:
            if dominio in dominios:
                continue
            dominios.add(dominio)
            nome, cor, logo = BADGES_SOCIAIS[dominio]
            adicionar(nome, href, cor, logo)
            continue

        # Link sem marca conhecida: usa o rótulo, e o rótulo que é a própria URL
        # vira o domínio sem "www." — "instagram.com" escrito à mão não deve
        # aparecer como selo "instagram.com" se não casou com a tabela acima.
        etiqueta = rotulo or dominio or "Link"
        cor = PALETA_RESERVA[sum(ord(letra) for letra in etiqueta) % len(PALETA_RESERVA)]
        adicionar(etiqueta, href, cor, "")

    if site.strip():
        adicionar("Site", site.strip(), "2F74C0", "")

    return escudos[:LIMITE_ESCUDOS]


def stack_consolidada_de(preparacao: analise.Preparacao) -> list[str]:
    """
    Junta a stack de todos os projetos numa lista única, sem repetição.

    Entra: preparação com as linhas já montadas.
    Sai: lista de tecnologias na ordem em que aparecem (destaques primeiro).

    Existe como função para as badges e a seção Stack usarem a MESMA conta:
    duas contagens diferentes fariam o topo do README dizer "Python · SQL ·
    FastAPI" e a seção Stack dizer outra coisa.
    """
    return generate.consolidar_stack(preparacao.destacados + preparacao.outros)


def montar_contexto(
    perfil: modelo.Perfil,
    preparacao: analise.Preparacao,
    graficos: list[dict[str, Any]] | None = None,
    template_id: str | None = None,
    modo_perfil: bool = False,
    banner: str = "",
    carrossel_svg: str = "",
) -> dict[str, Any]:
    """
    Reúne num dicionário tudo que qualquer template pode usar.

    Entra: perfil normalizado, a preparação (linhas + relatório), a lista de
    gráficos já gravados, o id do template, se é a versão enxuta de perfil, o
    caminho do banner e o do carrossel de certificados (vazios quando não há).
    Sai: contexto do Jinja2.

    O contexto é o MESMO para todos os visuais — trocar de template não pode
    mudar o dado, só a arrumação. Por isso tudo que é visual já vem resolvido
    aqui, e o .j2 não calcula nada.
    """
    todas_as_stack = [
        tecnologia
        for linha in preparacao.destacados + preparacao.outros
        for tecnologia in linha["stack"]
    ]
    stack_consolidada = stack_consolidada_de(preparacao)
    medidos = estatisticas.calcular(perfil, preparacao)

    return {
        "nome": perfil.nome,
        "bio": perfil.bio,
        "local": perfil.local,
        "site": perfil.site,
        "github": perfil.github,
        "links": [mascarar_contato(link) for link in perfil.links],
        "destaques": preparacao.destacados,
        "outros": preparacao.outros,
        "stack_consolidada": stack_consolidada,
        "badges": badges_da_stack(stack_consolidada, ESTILO_PADRAO),
        "badges_fortes": badges_da_stack(stack_consolidada, ESTILO_FORTE),
        "escudos": escudos_dos_links(perfil.links, perfil.github, perfil.site),
        "graficos": graficos or [],
        "banner": banner,
        "carrossel": carrossel_svg,
        "estatisticas": medidos["numeros"],
        "conquistas": medidos["conquistas"],
        # Só faz sentido mostrar a coluna de link se algum projeto tem link: em
        # modo offline sem endereço confirmado, a coluna sairia toda vazia.
        "tem_links": any(
            linha.get("link_texto") for linha in preparacao.destacados + preparacao.outros
        ),
        "template_id": template_id or templates_visuais.padrao(),
        "modo_perfil": modo_perfil,
        "tecnologias": len({tecnologia.casefold() for tecnologia in todas_as_stack}),
        "gerado_em": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "modo": (
            "offline (sem consulta à API do GitHub)"
            if preparacao.relatorio["modo"] == "offline"
            else "com dados públicos do GitHub"
        ),
        "modo_curto": "offline" if preparacao.relatorio["modo"] == "offline" else "online",
        "completude": preparacao.laudo.completude,
    }


def renderizar(
    perfil: modelo.Perfil,
    preparacao: analise.Preparacao,
    graficos: list[dict[str, Any]] | None = None,
    template_id: str | None = None,
    modo_perfil: bool = False,
    banner: str = "",
    carrossel_svg: str = "",
) -> str:
    """
    Gera o texto Markdown do README com o template escolhido.

    Entra: perfil normalizado, preparação já validada, gráficos, id do template,
           se é a versão de perfil, o caminho do banner e o do carrossel.
    Sai: texto completo em Markdown.
    Levanta modelo.ErroPerfil quando o template não existe ou está com problema —
    é erro de projeto, não do usuário, e a mensagem diz o caminho de saída.
    """
    from jinja2 import TemplateError

    nome_do_template = templates_visuais.nome_do_arquivo(template_id)
    ambiente = generate.criar_ambiente()
    try:
        template = ambiente.get_template(nome_do_template)
        return template.render(
            **montar_contexto(
                perfil, preparacao, graficos, template_id, modo_perfil, banner, carrossel_svg
            )
        )
    except TemplateError as erro:
        raise modelo.ErroPerfil(
            f"o template {nome_do_template} está com problema ({erro}). "
            "Restaure o arquivo da pasta templates/ ou escolha outro com --template."
        ) from erro


def gravar(texto: str, caminho: Path) -> Path:
    """
    Grava o README em UTF-8, criando a pasta de destino quando preciso.

    Entra: texto do README e caminho de destino.
    Sai: caminho gravado.
    """
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(texto, encoding="utf-8")
    return caminho
