# Imagem de desenvolvimento com Python 3.12 e Debian Bookworm.
FROM mcr.microsoft.com/devcontainers/python:3.12-bookworm

# Copia uma versão explícita do uv e do uvx da imagem oficial.
COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /uvx /usr/local/bin/

# Usa o usuário de desenvolvimento não root fornecido pela imagem base.
USER vscode
