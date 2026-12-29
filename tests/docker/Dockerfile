# Runs the unit tests, then drives real interactive shells through a pty.
# Pick the base with --build-arg BASE=...; see run.sh.
ARG BASE=mcr.microsoft.com/powershell:latest
FROM ${BASE}
RUN if command -v apk >/dev/null; then apk add --no-cache python3 py3-pytest zsh; \
    else apt-get update && apt-get install -y --no-install-recommends python3 python3-pytest zsh \
         && rm -rf /var/lib/apt/lists/*; fi
ENV LANG=C.UTF-8 POWERSHELL_TELEMETRY_OPTOUT=1 POWERSHELL_UPDATECHECK=Off
WORKDIR /app
COPY pyproject.toml ./
COPY termi_anime ./termi_anime
COPY tests ./tests
CMD ["sh", "-c", "python3 -m pytest -q -p no:cacheprovider && python3 tests/docker/e2e.py"]
