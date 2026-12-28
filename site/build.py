"""Gera o portal de uma lista de entradas explícita, sem dependências externas."""

from argparse import ArgumentParser
from html import escape
from pathlib import Path
import re

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
REPOSITORY = "https://github.com/AdryRocha/accounting-agent"
PUBLISHED_TREE = REPOSITORY + "/tree/v0.4.0"
PUBLISHED_FILES = REPOSITORY + "/blob/v0.4.0"
ADRS = (
    "0001-decimal.md", "0002-function-calling.md", "0003-supervisao.md",
    "0004-orcamento.md", "0005-estorno.md", "0006-offline.md",
    "0007-planejamento-registrado.md",
)
GATES = (
    "G03-A.md", "GDOC.1.md", "GDOC.2.md", "G04.1.md", "G04.5.md",
    "G04.5-comparativo.md", "G04.5-B2-C2.md", "G04.6.md",
)
ARCHIFY_FILES = (
    "arquitetura.html", "agent-loop.html", "archify-apache.txt", "archify-mit.txt",
    "archify-notice.txt", "third-party-notices.txt", "identity.css",
)
RECORDS = {
    **{Path(name).with_suffix(".html").name: ROOT / "docs/adr" / name for name in ADRS},
    **{Path(name).with_suffix(".html").name: ROOT / "docs/gates" / name for name in GATES},
    "arquitetura.html": ROOT / "docs/arquitetura.md",
}
PUBLIC_FILES = frozenset({
    "index.html", "style.css", "portal.js", ".nojekyll", "assets/logo.png",
    *(f"archify/{name}" for name in ARCHIFY_FILES),
    *(f"registros/{name}" for name in RECORDS),
})


def build_outline() -> str:
    """Converte a hierarquia Markdown autoral em ramos HTML acessíveis."""
    lines = (ROOT / "docs/curso/mapa-aulas.md").read_text(encoding="utf-8").splitlines()
    branches: list[tuple[int, str, list]] = []
    roots = []
    lessons = []
    for line in lines:
        match = re.fullmatch(r"(#{1,3}|-) (.+)", line)
        if not match:
            continue
        prefix, label = match.groups()
        level = 4 if prefix == "-" else len(prefix)
        if level == 3:
            lessons.append(int(label.split()[1]))
        while branches and branches[-1][0] >= level:
            branches.pop()
        node = (level, label, [])
        (branches[-1][2] if branches else roots).append(node)
        branches.append(node)
    if lessons != list(range(1, 25)) or len(roots) != 1:
        raise ValueError("O mapa precisa ter uma raiz e 24 posições ordenadas.")

    def render(node: tuple, *, root: bool = False) -> str:
        level, label, children = node
        marker = ' id="mapa-fonte" open' if root else ""
        if label.startswith("Planejadas"):
            marker += ' data-fold="true"'
        content = f"<summary>{escape(label)}</summary>"
        if children:
            content += '<div class="branches">' + "".join(render(child) for child in children) + "</div>"
        elif level == 4:
            return f'<span class="map-leaf">{escape(label)}</span>'
        return f"<details{marker}>{content}</details>"

    return '<div class="outline">' + render(roots[0], root=True) + "</div>"


def build_adrs() -> str:
    """Inclui apenas os títulos e decisões dos ADRs selecionados."""
    cards = []
    for filename in ADRS:
        source = (ROOT / "docs/adr" / filename).read_text(encoding="utf-8")
        title = source.splitlines()[0].removeprefix("# ")
        heading = "## Decisão e consequências\n\n"
        decision = source.split(heading, 1)[1].split("\n\n", 1)[0]
        link = Path(filename).with_suffix(".html").name
        cards.append(f'<div><dt><a href="registros/{link}">{escape(title)}</a></dt><dd>{escape(decision)}</dd></div>')
    return '<dl class="ledger">' + "".join(cards) + "</dl>"


def build_record(source: Path) -> str:
    """Apresenta o documento original como texto, sem interpretar HTML ou scripts."""
    heading, _, body = source.read_text(encoding="utf-8").partition("\n")
    title = escape(heading.removeprefix("# "))
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} · AccountingAgent</title>
  <link rel="stylesheet" href="../style.css">
</head>
<body>
  <main class="record">
    <p><a href="../index.html">Voltar ao portfólio</a></p>
    <h1>{title}</h1>
    <pre>{escape(body.strip())}</pre>
  </main>
</body>
</html>
"""


def main() -> None:
    """Escreve um novo diretório publicável e evita sobrescrever builds anteriores."""
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Novo diretório de saída.")
    output = parser.parse_args().output
    page = (SITE / "index.html").read_text(encoding="utf-8")
    replacements = {
        "repo": PUBLISHED_FILES,
        "github": REPOSITORY,
        "tree": PUBLISHED_TREE,
        "code": PUBLISHED_FILES + "/src/accounting_agent",
        "map_outline": build_outline(),
        "adr_cards": build_adrs(),
    }
    page = re.sub(r"\{\{(\w+)\}\}", lambda match: replacements[match[1]], page)
    output.mkdir(parents=True, exist_ok=False)
    (output / "index.html").write_text(page, encoding="utf-8", newline="\n")
    for asset in ("style.css", "portal.js"):
        (output / asset).write_bytes((SITE / asset).read_bytes())
    (output / "assets").mkdir()
    (output / "assets/logo.png").write_bytes((ROOT / "docs/assets/identidade/logo.png").read_bytes())
    (output / "archify").mkdir()
    for name in ARCHIFY_FILES:
        (output / "archify" / name).write_bytes((SITE / "archify" / name).read_bytes())
    (output / "registros").mkdir()
    for name, source in RECORDS.items():
        (output / "registros" / name).write_text(build_record(source), encoding="utf-8", newline="\n")
    (output / ".nojekyll").touch()
    print(f"Portal gerado em {output}")


if __name__ == "__main__":
    main()
