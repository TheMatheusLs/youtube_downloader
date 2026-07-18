"""Download logic built on top of yt-dlp, with tqdm progress reporting."""

from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path
from typing import Any

from tqdm import tqdm
from yt_dlp import YoutubeDL

from youtube_downloader.config import (
    CONCURRENT_FRAGMENTS,
    DEFAULT_AUDIO_QUALITY,
    DEFAULT_PLAYER_CLIENTS,
    DEFAULT_QUALITY,
    FRAGMENT_RETRIES,
    OUTPUT_TEMPLATE,
    RETRIES,
    SOCKET_TIMEOUT,
)

logger = logging.getLogger(__name__)

_DESC_WIDTH = 42


def _truncate(text: str, width: int = _DESC_WIDTH) -> str:
    """Pad or shorten text so progress bars line up with each other."""
    if len(text) <= width:
        return text.ljust(width)
    return text[: width - 1] + "…"


class _ProgressBar:
    """Turn yt-dlp progress hook callbacks into one tqdm bar per downloaded file."""

    def __init__(self, prefix: str, fallback: str) -> None:
        self._prefix = prefix
        self._fallback = fallback
        self._bar: Any | None = None

    def __call__(self, status: dict[str, Any]) -> None:
        state = status.get("status")
        if state == "downloading":
            bar = self._ensure_bar(status)
            downloaded = int(status.get("downloaded_bytes") or 0)
            if bar.total is not None and downloaded > bar.total:
                bar.total = downloaded
            bar.update(downloaded - bar.n)
        elif state == "finished":
            self.close()

    def _ensure_bar(self, status: dict[str, Any]) -> Any:
        if self._bar is None:
            info = status.get("info_dict") or {}
            title = info.get("title") or self._fallback
            self._bar = tqdm(
                total=status.get("total_bytes") or status.get("total_bytes_estimate"),
                desc=f"{self._prefix} {_truncate(str(title))}",
                unit="B",
                unit_scale=True,
                unit_divisor=1024,
                dynamic_ncols=True,
            )
        return self._bar

    def close(self) -> None:
        if self._bar is not None:
            if self._bar.total is not None:
                self._bar.update(self._bar.total - self._bar.n)
            self._bar.close()
            self._bar = None


class YouTubeDownloader:
    """Download videos or audio from YouTube, one URL at a time."""

    def __init__(
        self,
        output_dir: Path,
        *,
        audio_only: bool = False,
        quality: str = DEFAULT_QUALITY,
        audio_quality: str = DEFAULT_AUDIO_QUALITY,
        write_metadata: bool = True,
        player_clients: str = DEFAULT_PLAYER_CLIENTS,
        cookies_from_browser: str | None = None,
        cookies_file: Path | None = None,
    ) -> None:
        self.output_dir = output_dir
        self.audio_only = audio_only
        self.quality = quality
        self.audio_quality = audio_quality
        self.write_metadata = write_metadata
        self.player_clients = player_clients
        self.cookies_from_browser = cookies_from_browser
        self.cookies_file = cookies_file

    @staticmethod
    def check_dependencies() -> None:
        """Fail early when FFmpeg is missing; warn when Node.js is."""
        if shutil.which("ffmpeg") is None:
            raise RuntimeError(
                "FFmpeg não encontrado no PATH. "
                "Instale-o para juntar vídeo+áudio e converter para MP3."
            )

        if shutil.which("node"):
            logger.debug("Node.js encontrado.")
        else:
            logger.warning("Node.js não encontrado. Alguns vídeos podem falhar.")

    def _format_selector(self) -> str:
        if self.audio_only:
            return "bestaudio/best"
        if self.quality == "best":
            return "bestvideo+bestaudio/best"
        height = self.quality
        return f"bestvideo[height<=?{height}]+bestaudio/best[height<=?{height}]"

    def options(self) -> dict[str, Any]:
        """Build the yt-dlp option dict for the configured mode and quality."""
        options: dict[str, Any] = {
            "format": self._format_selector(),
            "outtmpl": str(self.output_dir / OUTPUT_TEMPLATE),
            "concurrent_fragment_downloads": CONCURRENT_FRAGMENTS,
            "retries": RETRIES,
            "fragment_retries": FRAGMENT_RETRIES,
            "socket_timeout": SOCKET_TIMEOUT,
            "continuedl": True,
            "noplaylist": True,
            "ignoreerrors": False,
            # tqdm owns the terminal output.
            "quiet": True,
            "no_warnings": True,
            "noprogress": True,
            # Solver de desafios do YouTube.
            "js_runtimes": {"node": {}},
            "remote_components": "ejs:github",
            "extractor_args": {
                "youtube": {"player_client": self.player_clients.split(",")},
            },
        }

        if self.cookies_from_browser:
            options["cookiesfrombrowser"] = (self.cookies_from_browser,)
        if self.cookies_file:
            options["cookiefile"] = str(self.cookies_file)

        if self.audio_only:
            options["postprocessors"] = [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": self.audio_quality,
                }
            ]
        else:
            options["merge_output_format"] = "mp4"

        return options

    def _write_metadata(self, info: dict[str, Any], media_path: Path) -> None:
        metadata = {
            "id": info.get("id"),
            "title": info.get("title"),
            "uploader": info.get("uploader"),
            "duration": info.get("duration"),
            "view_count": info.get("view_count"),
            "webpage_url": info.get("webpage_url"),
        }
        target = metadata_path_for(media_path)
        target.write_text(
            json.dumps(metadata, indent=4, ensure_ascii=False),
            encoding="utf-8",
        )

    def download(self, url: str, progress: _ProgressBar | None = None) -> None:
        """Download a single URL, raising on failure."""
        self.output_dir.mkdir(parents=True, exist_ok=True)

        options = self.options()
        if progress is not None:
            options["progress_hooks"] = [progress]

        with YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)

            if info is None:
                raise RuntimeError(f"Não foi possível extrair informações de {url}")

            if self.write_metadata:
                self._write_metadata(info, Path(ydl.prepare_filename(info)))

    def download_many(self, urls: list[str]) -> list[str]:
        """Download every URL and return the ones that failed.

        A failure on one URL never aborts the batch.
        """
        self.output_dir.mkdir(parents=True, exist_ok=True)

        failed: list[str] = []
        total = len(urls)

        for index, url in enumerate(urls, start=1):
            progress = _ProgressBar(f"[{index}/{total}]", url)
            try:
                self.download(url, progress=progress)
            except Exception as exc:  # noqa: BLE001 - one bad URL must not kill the batch
                failed.append(url)
                progress.close()
                tqdm.write(f"[{index}/{total}] falhou: {url}\n    {exc}")
            finally:
                progress.close()

        return failed


def metadata_path_for(media_path: Path) -> Path:
    """The metadata JSON sits beside the media file and shares its name."""
    return media_path.with_suffix(".json")


def read_urls_file(path: Path) -> list[str]:
    """Read one URL per line, skipping blank lines and `#` comments."""
    urls: list[str] = []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        urls.append(line)
    return urls
