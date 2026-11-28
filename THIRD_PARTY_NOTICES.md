# Licenças de terceiros — PerfilAdaptativo

Este projeto distribui **seis templates de README** em `templates/`. Todos são
**desenhos originais**, escritos para este repositório, sob a licença MIT do
projeto (ver `LICENSE`). Nenhum arquivo de terceiro foi copiado, colado ou
adaptado linha a linha.

Os repositórios abaixo foram **referência de estilo** (ideia de layout, tom,
organização de seção). Ideia de layout não é obra protegida; código e texto são.
Por isso a atribuição aparece aqui mesmo quando nada foi reutilizado: dar crédito
a quem inspirou é parte de trabalhar em público.

## 1. DMS-ranil/Profile-Templetes — referência do template `minimal`

- Repositório: <https://github.com/DMS-ranil/Profile-Templetes>
- Licença declarada: **MIT** (confirmada na API do GitHub em 16/11/2026)
- Uso neste projeto: referência de estilo para `templates/minimal/profile.md.j2`
  (tabela simples, badges básicos, seção de projetos em lista).
- Conteúdo reutilizado: **nenhum arquivo**. Template escrito do zero.

Texto da licença MIT do projeto de referência (aplicável ao material original
dele, não ao nosso):

```text
MIT License

Copyright (c) os autores de DMS-ranil/Profile-Templetes

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

> Se algum dia você adaptar um arquivo do repositório original, copie também o
> aviso de copyright exato que está lá dentro — o texto acima é o modelo padrão,
> e o titular real consta no arquivo `LICENSE` de origem.

## 2. morgan-mordata/morgan-mordata — referência do template `dark-terminal`

- Repositório: <https://github.com/morgan-mordata/morgan-mordata>
- Licença declarada: **MIT** (confirmada na API do GitHub em 16/11/2026)
- Uso neste projeto: referência de estilo para
  `templates/dark-terminal/profile.md.j2` (estética de terminal, bloco de
  console, cores fortes).
- Conteúdo reutilizado: **nenhum arquivo**. Banner e template são gerados por
  `perfil_adaptativo/graficos.py` com os dados do próprio perfil.

Texto da licença MIT do projeto de referência (idem acima quanto ao titular):

```text
MIT License

Copyright (c) os autores de morgan-mordata/morgan-mordata

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## 3. Jenesyx/pretty-github — referência do template `animated`

- Repositório: <https://github.com/Jenesyx/pretty-github>
- Licença declarada: **não confirmada**. A API do GitHub devolve
  `NOASSERTION` (não reconheceu licença padrão) em 16/11/2026.
- Uso neste projeto: apenas a **ideia geral** de layout colorido com animação e
  destaque para projetos. Nenhum arquivo, trecho, texto ou SVG foi copiado.
- Conteúdo reutilizado: **nenhum**, justamente por falta de licença clara. O
  banner animado é desenhado por `graficos.gerar_banner(animado=True)`.

### Por que este terceiro item não traz o texto MIT

Colocar um texto de licença que o repositório de origem não declara seria
inventar permissão — e permissão inventada não protege ninguém. Se o autor
publicar a licença (MIT ou outra) e você quiser **reutilizar** material dele,
atualize este arquivo com o texto exato e o aviso de copyright do repositório
antes de copiar qualquer coisa.

## 4. abhisheknaiidu/awesome-github-profile-readme — referência do `cards`

- Repositório: <https://github.com/abhisheknaiidu/awesome-github-profile-readme>
- Licença declarada: **CC0-1.0** (confirmada na API do GitHub em 28/11/2026)
- Uso neste projeto: referência da **ideia** de galeria de perfis com cartões.
  O `templates/cards/profile.md.j2` foi escrito do zero.
- Conteúdo reutilizado: **nenhum arquivo**.

## 5. rahuldkjain/github-profile-readme-generator — referência do `compact`

- Repositório: <https://github.com/rahuldkjain/github-profile-readme-generator>
- Licença declarada: **Apache-2.0** (confirmada na API do GitHub em 28/11/2026)
- Uso neste projeto: referência da **ideia** de perfil curto em uma página.
  O `templates/compact/profile.md.j2` foi escrito do zero.
- Conteúdo reutilizado: **nenhum arquivo**.

## 6. Ileriayo/markdown-badges — referência do `badges`

- Repositório: <https://github.com/Ileriayo/markdown-badges>
- Licença declarada: **MIT** (confirmada na API do GitHub em 28/11/2026)
- Uso neste projeto: referência da **ideia** de vitrine de selos.
  O `templates/badges/profile.md.j2` foi escrito do zero.
- Conteúdo reutilizado: **nenhum arquivo**.

## 7. shields.io e Simple Icons — imagens dos selos

- shields.io: <https://github.com/badges/shields> — **Apache-2.0**
- Simple Icons: <https://github.com/simple-icons/simple-icons> — **CC0-1.0**

O projeto **não distribui** arquivo de nenhum dos dois. O que ele faz é montar a
URL de um selo (`https://img.shields.io/badge/...`) e citar o nome do ícone
(`logo=python`), como qualquer README público faz. A imagem é desenhada no
servidor do shields.io no momento em que o README é exibido; o ícone vem do
catálogo do Simple Icons.

Marcas que pediram remoção do Simple Icons (LinkedIn, Slack, VS Code, AWS,
Windows, entre outras) continuam no catálogo de selos **sem o desenho**: o selo
mantém nome e cor da marca. Nenhum logo foi baixado, recolorido ou embutido.

## Resumo

| Template | Referência de ideia | Licença da referência | Arquivo copiado? |
|---|---|---|---|
| `minimal` | DMS-ranil/Profile-Templetes | MIT | Não |
| `dark-terminal` | morgan-mordata/morgan-mordata | MIT | Não |
| `animated` | Jenesyx/pretty-github | não declarada | Não |
| `cards` | abhisheknaiidu/awesome-github-profile-readme | CC0-1.0 | Não |
| `compact` | rahuldkjain/github-profile-readme-generator | Apache-2.0 | Não |
| `badges` | Ileriayo/markdown-badges | MIT | Não |

| Selos | Fonte | Licença | Arquivo copiado? |
|---|---|---|---|
| imagem do selo | shields.io | Apache-2.0 | Não (só a URL) |
| nome/cor do ícone | Simple Icons | CC0-1.0 | Não (só o slug) |

Dúvida sobre atribuição? Abra uma Issue — prefiro corrigir o crédito a deixar
alguém sem reconhecimento.
