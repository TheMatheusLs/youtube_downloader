"""Tunables and defaults shared by the CLI and the downloader."""

from pathlib import Path

BASE_DIR = Path.cwd()

DOWNLOAD_DIR = BASE_DIR / "downloads"

# O ID vem primeiro para que duas aulas de mesmo título não sobrescrevam uma à outra.
OUTPUT_TEMPLATE = "%(id)s - %(title)s.%(ext)s"

QUALITY_CHOICES = ("best", "1080", "720", "480", "360")
AUDIO_QUALITY_CHOICES = ("320", "192", "128")

DEFAULT_QUALITY = "best"
DEFAULT_AUDIO_QUALITY = "192"

# Clientes de player consultados no YouTube. Os clientes padrão às vezes só devolvem
# streams protegidos por DRM (ou sem URL, por causa do experimento SABR), e o vídeo
# aparece como "This video is not available" mesmo estando acessível no navegador.
# Somar o cliente `android` recupera um formato progressivo utilizável nesses casos.
DEFAULT_PLAYER_CLIENTS = "default,android"

# Long lectures: keep partial files around and retry hard before giving up.
RETRIES = 10
FRAGMENT_RETRIES = 10
SOCKET_TIMEOUT = 30
CONCURRENT_FRAGMENTS = 4
