"""Verifica a lista publicável, os destinos locais e padrões sensíveis."""

from argparse import ArgumentParser
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from build import ARCHIFY_FILES, PUBLIC_FILES

SENSITIVE = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\bsk-(?:proj-)?[a-z0-9_-]{20,}|"
    r"\b(?:gh[pousr]_|github_pat_|AKIA|ASIA)[a-z0-9_]{16,}|"
    r"\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b|"
    r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b|"
    r"/(?:workspaces|home|tmp)/[^\s<\x22\x27]+|\b[\w.-]+\.ipynb\b",
    re.IGNORECASE,
)


class Page(HTMLParser):
    """Coleta âncoras e destinos de páginas produzidas pelo portal."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.anchors: set[str] = set()
        self.links: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        anchor = attributes.get("id")
        if anchor:
            if anchor in self.anchors:
                raise ValueError(f"Identificador repetido: {anchor}")
            self.anchors.add(anchor)
        key = {"a": "href", "img": "src", "link": "href", "script": "src"}.get(tag)
        if key and attributes.get(key):
            self.links.add(attributes[key])


def verify(root: Path) -> tuple[int, int]:
    """Exige a lista exata de arquivos e verifica links sem acessar a rede."""
    if root.is_symlink():
        raise ValueError("Diretório de publicação é um symlink.")
    members = list(root.rglob("*"))
    if any(path.is_symlink() or not (path.is_file() or path.is_dir()) for path in members):
        raise ValueError("Artefato com membro de tipo inválido.")
    paths = {path.relative_to(root).as_posix() for path in members if path.is_file()}
    if paths != PUBLIC_FILES:
        raise ValueError("O artefato diverge da lista de arquivos publicáveis.")

    pages = {}
    for file in sorted(paths):
        if file == "assets/logo.png":
            # A marca é o único binário do pacote. O PNG não deve transportar texto.
            image = (root / file).read_bytes()
            if not image.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ValueError("Formato inválido para a marca do portal.")
            offset = 8
            chunk = None
            while offset + 12 <= len(image):
                size = int.from_bytes(image[offset:offset + 4], "big")
                chunk = image[offset + 4:offset + 8]
                offset += 12 + size
                if chunk in {b"tEXt", b"zTXt", b"iTXt", b"eXIf"}:
                    raise ValueError("A marca contém metadados não publicáveis.")
                if chunk == b"IEND":
                    break
            if chunk != b"IEND" or offset != len(image):
                raise ValueError("Marca PNG truncada ou com conteúdo adicional.")
            continue
        data = (root / file).read_text(encoding="utf-8")
        if SENSITIVE.search(data):
            raise ValueError(f"Padrão sensível encontrado no artefato: {file}")
        if file in {f"archify/{name}" for name in ARCHIFY_FILES}:
            if re.search(r'<script[^>]+\bsrc\s*=\s*["\x27]https?://', data, re.I):
                raise ValueError(f"Script remoto inesperado: {file}")
        elif file.endswith(".html"):
            page = Page()
            page.feed(data)
            pages[file] = page

    checked = 0
    for file, page in pages.items():
        for link in page.links:
            parsed = urlsplit(link)
            if parsed.scheme or parsed.netloc:
                if parsed.scheme != "https" or parsed.netloc != "github.com":
                    raise ValueError(f"Destino externo inesperado em {file}")
            else:
                base = (root / file).parent
                path = (base / unquote(parsed.path)).resolve() if parsed.path else (root / file).resolve()
                if not path.is_relative_to(root):
                    raise ValueError(f"Destino fora do artefato em {file}")
                target = path.relative_to(root).as_posix()
                if target not in paths or (
                    parsed.fragment and unquote(parsed.fragment) not in pages[target].anchors
                ):
                    raise ValueError(f"Destino ausente em {file}: {link}")
            checked += 1
    return len(paths), checked


def main() -> None:
    """Executa a auditoria do diretório pronto para upload."""
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    root = parser.parse_args().output.absolute()
    files, links = verify(root)
    print(f"Artefato verificado: {files} arquivos e {links} destinos.")


if __name__ == "__main__":
    main()
