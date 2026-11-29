"""Falha se alguma imagem do Compose tiver CVE crítico ou alto com correção disponível.

Usa o Trivy (open source, sem conta) em container, com acesso ao Docker local para ler as
imagens construídas pelo Compose. CVEs sem correção ou de severidade média/baixa não falham o
teste: são comuns em pacotes do sistema operacional e não há ação possível até o upstream
publicar a correção. A primeira execução baixa a base de vulnerabilidades (fica em cache no
volume `ml-data-lab-trivy-cache`). Requer Docker em execução e acesso à internet.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
TRIVY_IMAGE = "aquasec/trivy:0.76.2"
LOCAL_IMAGE_SUFFIX = ":local"  # imagens construídas pelo Compose (backend e frontend)
TIMEOUT_SECONDS = 900

# Exceções documentadas (revisar a cada atualização da imagem base):
# - gosu (imagem oficial do PostgreSQL): só troca de root para o usuário postgres na
#   inicialização do container; não abre rede nem usa TLS/HTTP. Os CVEs apontados vêm da
#   biblioteca padrão do Go com que foi compilado e não são alcançáveis por esse uso.
SKIPPED_FILES = {"ml-data-lab-postgres:local": ["usr/local/bin/gosu"]}


def run(*command: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=REPOSITORY_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=TIMEOUT_SECONDS,
        check=False,
    )


def docker_running() -> bool:
    return shutil.which("docker") is not None and run("docker", "info").returncode == 0


def compose_images() -> list[str]:
    if not docker_running():
        return []
    result = run("docker", "compose", "config", "--images")
    return sorted({line.strip() for line in result.stdout.splitlines() if line.strip()})


@pytest.fixture(scope="module", autouse=True)
def require_docker() -> None:
    if not docker_running():
        pytest.skip("Docker não está disponível ou não está em execução")


@pytest.mark.parametrize("image", compose_images())
def test_image_has_no_fixable_critical_or_high_cves(image: str) -> None:
    if image.endswith(LOCAL_IMAGE_SUFFIX) and run("docker", "image", "inspect", image).returncode:
        pytest.skip(f"{image} ainda não foi construída: execute `docker compose build`")

    skip_files = [arg for path in SKIPPED_FILES.get(image, []) for arg in ("--skip-files", path)]
    result = run(
        "docker",
        "run",
        "--rm",
        "-v",
        "/var/run/docker.sock:/var/run/docker.sock",
        "-v",
        "ml-data-lab-trivy-cache:/root/.cache/",
        TRIVY_IMAGE,
        "image",
        "--scanners",
        "vuln",
        "--severity",
        "CRITICAL,HIGH",
        "--ignore-unfixed",
        "--exit-code",
        "1",
        "--no-progress",
        *skip_files,
        image,
    )

    assert result.returncode == 0, (
        f"{image}: CVEs críticos/altos com correção disponível\n{result.stdout}{result.stderr}"
    )
