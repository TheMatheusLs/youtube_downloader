"""Command line interface for the YouTube downloader."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from youtube_downloader.config import (
    AUDIO_QUALITY_CHOICES,
    DEFAULT_AUDIO_QUALITY,
    DEFAULT_PLAYER_CLIENTS,
    DEFAULT_QUALITY,
    DOWNLOAD_DIR,
    QUALITY_CHOICES,
)
from youtube_downloader.downloader import YouTubeDownloader, read_urls_file

logger = logging.getLogger(__name__)


def force_utf8_output() -> None:
    """Windows defaults Python's stdout to cp1252, which mangles every accent we print."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="youtube-downloader",
        description="Baixa vídeos do YouTube (inclusive não listados) em vídeo+áudio ou só áudio.",
    )

    parser.add_argument(
        "urls",
        nargs="*",
        metavar="URL",
        help="Uma ou mais URLs de vídeo",
    )
    parser.add_argument(
        "-f",
        "--file",
        type=Path,
        help="Arquivo .txt com uma URL por linha (linhas vazias e '#' são ignoradas)",
    )
    parser.add_argument(
        "-a",
        "--audio-only",
        action="store_true",
        help="Baixa somente o áudio e converte para MP3",
    )
    parser.add_argument(
        "-q",
        "--quality",
        choices=QUALITY_CHOICES,
        default=DEFAULT_QUALITY,
        help=f"Resolução máxima do vídeo (padrão: {DEFAULT_QUALITY})",
    )
    parser.add_argument(
        "--audio-quality",
        choices=AUDIO_QUALITY_CHOICES,
        default=DEFAULT_AUDIO_QUALITY,
        help=f"Bitrate do MP3 em kbps (padrão: {DEFAULT_AUDIO_QUALITY})",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=DOWNLOAD_DIR,
        help="Diretório de destino (padrão: ./downloads)",
    )
    parser.add_argument(
        "--no-metadata",
        action="store_true",
        help="Não grava o arquivo .json com os metadados do vídeo",
    )
    parser.add_argument(
        "--player-client",
        default=DEFAULT_PLAYER_CLIENTS,
        metavar="CLIENTES",
        help=(
            "Clientes de player do YouTube, separados por vírgula "
            f"(padrão: {DEFAULT_PLAYER_CLIENTS}). Tente 'android' sozinho "
            "quando o vídeo aparecer como indisponível"
        ),
    )
    parser.add_argument(
        "--cookies-from-browser",
        metavar="NAVEGADOR",
        help="Usa os cookies do navegador (chrome, edge, firefox...) para vídeos que exigem login",
    )
    parser.add_argument(
        "--cookies",
        type=Path,
        metavar="ARQUIVO",
        help="Usa um cookies.txt exportado do navegador",
    )

    return parser


def collect_urls(args: argparse.Namespace) -> list[str]:
    """Merge positional URLs with the ones read from --file, preserving order."""
    urls: list[str] = list(args.urls)

    if args.file:
        if not args.file.is_file():
            raise SystemExit(f"Arquivo não encontrado: {args.file}")
        urls.extend(read_urls_file(args.file))

    if not urls:
        raise SystemExit("Informe ao menos uma URL ou use --file.")

    return urls


def main() -> int:
    force_utf8_output()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")

    args = build_parser().parse_args()
    urls = collect_urls(args)

    downloader = YouTubeDownloader(
        output_dir=args.output,
        audio_only=args.audio_only,
        quality=args.quality,
        audio_quality=args.audio_quality,
        write_metadata=not args.no_metadata,
        player_clients=args.player_client,
        cookies_from_browser=args.cookies_from_browser,
        cookies_file=args.cookies,
    )

    try:
        downloader.check_dependencies()
    except RuntimeError as exc:
        raise SystemExit(str(exc)) from exc

    modo = "áudio (MP3)" if args.audio_only else f"vídeo ({args.quality})"
    logger.info("%s URL(s) | modo: %s | destino: %s", len(urls), modo, args.output)

    failed = downloader.download_many(urls)

    baixados = len(urls) - len(failed)
    logger.info("Concluído: %s de %s baixado(s).", baixados, len(urls))

    if failed:
        logger.error("Falharam %s URL(s):", len(failed))
        for url in failed:
            logger.error("  %s", url)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
