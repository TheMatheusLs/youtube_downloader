"""Unit tests for option building and URL collection (no network access)."""

from pathlib import Path

import pytest

from youtube_downloader.downloader import (
    YouTubeDownloader,
    metadata_path_for,
    read_urls_file,
)
from youtube_downloader.main import build_parser, collect_urls


def make_downloader(tmp_path: Path, **kwargs: object) -> YouTubeDownloader:
    return YouTubeDownloader(output_dir=tmp_path, **kwargs)  # type: ignore[arg-type]


class TestVideoOptions:
    def test_best_quality_has_no_height_cap(self, tmp_path: Path) -> None:
        options = make_downloader(tmp_path).options()

        assert options["format"] == "bestvideo+bestaudio/best"
        assert "height" not in options["format"]

    @pytest.mark.parametrize("quality", ["1080", "720", "480", "360"])
    def test_quality_caps_video_height(self, tmp_path: Path, quality: str) -> None:
        options = make_downloader(tmp_path, quality=quality).options()

        assert options["format"] == (
            f"bestvideo[height<=?{quality}]+bestaudio/best[height<=?{quality}]"
        )

    def test_video_mode_merges_into_mp4(self, tmp_path: Path) -> None:
        options = make_downloader(tmp_path).options()

        assert options["merge_output_format"] == "mp4"
        assert "postprocessors" not in options

    def test_output_template_lives_under_output_dir(self, tmp_path: Path) -> None:
        options = make_downloader(tmp_path).options()

        assert options["outtmpl"] == str(tmp_path / "%(id)s - %(title)s.%(ext)s")

    def test_filename_starts_with_the_video_id(self, tmp_path: Path) -> None:
        # Duas aulas de mesmo título não podem sobrescrever uma à outra.
        template = Path(make_downloader(tmp_path).options()["outtmpl"]).name

        assert template.startswith("%(id)s")


class TestAudioOptions:
    def test_audio_only_selects_best_audio(self, tmp_path: Path) -> None:
        options = make_downloader(tmp_path, audio_only=True).options()

        assert options["format"] == "bestaudio/best"
        assert "merge_output_format" not in options

    def test_audio_only_extracts_mp3(self, tmp_path: Path) -> None:
        options = make_downloader(tmp_path, audio_only=True).options()

        (postprocessor,) = options["postprocessors"]
        assert postprocessor["key"] == "FFmpegExtractAudio"
        assert postprocessor["preferredcodec"] == "mp3"

    @pytest.mark.parametrize("bitrate", ["320", "192", "128"])
    def test_audio_quality_sets_bitrate(self, tmp_path: Path, bitrate: str) -> None:
        options = make_downloader(tmp_path, audio_only=True, audio_quality=bitrate).options()

        (postprocessor,) = options["postprocessors"]
        assert postprocessor["preferredquality"] == bitrate

    def test_quality_flag_is_ignored_in_audio_mode(self, tmp_path: Path) -> None:
        options = make_downloader(tmp_path, audio_only=True, quality="720").options()

        assert options["format"] == "bestaudio/best"


class TestResilienceOptions:
    def test_long_downloads_resume_and_retry(self, tmp_path: Path) -> None:
        options = make_downloader(tmp_path).options()

        assert options["continuedl"] is True
        assert options["retries"] > 0
        assert options["fragment_retries"] > 0

    def test_batch_failures_are_not_swallowed_by_ytdlp(self, tmp_path: Path) -> None:
        # download_many does its own per-URL error handling, so yt-dlp must raise.
        options = make_downloader(tmp_path).options()

        assert options["ignoreerrors"] is False

    def test_ytdlp_info_dump_is_never_written(self, tmp_path: Path) -> None:
        # Só gravamos o resumo próprio; o .info.json do yt-dlp é grande e redundante.
        assert "writeinfojson" not in make_downloader(tmp_path).options()


class TestMetadataPath:
    def test_json_shares_the_media_name(self) -> None:
        media = Path("downloads/abc123 - Aula de Sistemas.mp4")

        assert metadata_path_for(media) == Path("downloads/abc123 - Aula de Sistemas.json")

    def test_works_for_audio_downloads(self) -> None:
        media = Path("downloads/abc123 - Aula de Sistemas.mp3")

        assert metadata_path_for(media) == Path("downloads/abc123 - Aula de Sistemas.json")

    def test_dots_in_the_title_are_preserved(self) -> None:
        media = Path("downloads/abc123 - Aula 1. Introdução.mp4")

        assert metadata_path_for(media) == Path("downloads/abc123 - Aula 1. Introdução.json")


class TestPlayerClientOptions:
    def test_android_is_included_by_default(self, tmp_path: Path) -> None:
        # Sem o cliente android, vídeos com streams SABR/DRM falham como "not available".
        clients = make_downloader(tmp_path).options()["extractor_args"]["youtube"]["player_client"]

        assert "android" in clients

    def test_player_clients_are_split_into_a_list(self, tmp_path: Path) -> None:
        downloader = make_downloader(tmp_path, player_clients="default,android,ios")

        clients = downloader.options()["extractor_args"]["youtube"]["player_client"]

        assert clients == ["default", "android", "ios"]

    def test_single_client_is_still_a_list(self, tmp_path: Path) -> None:
        downloader = make_downloader(tmp_path, player_clients="android")

        assert downloader.options()["extractor_args"]["youtube"]["player_client"] == ["android"]


class TestCookieOptions:
    def test_no_cookie_options_by_default(self, tmp_path: Path) -> None:
        options = make_downloader(tmp_path).options()

        assert "cookiesfrombrowser" not in options
        assert "cookiefile" not in options

    def test_cookies_from_browser(self, tmp_path: Path) -> None:
        options = make_downloader(tmp_path, cookies_from_browser="firefox").options()

        assert options["cookiesfrombrowser"] == ("firefox",)

    def test_cookies_file(self, tmp_path: Path) -> None:
        cookies = tmp_path / "cookies.txt"

        options = make_downloader(tmp_path, cookies_file=cookies).options()

        assert options["cookiefile"] == str(cookies)


class TestReadUrlsFile:
    def test_skips_blank_lines_and_comments(self, tmp_path: Path) -> None:
        urls_file = tmp_path / "urls.txt"
        urls_file.write_text(
            "\n".join(
                [
                    "# aulas",
                    "https://youtu.be/aaa",
                    "",
                    "   ",
                    "https://youtu.be/bbb",
                    "# https://youtu.be/ccc",
                ]
            ),
            encoding="utf-8",
        )

        assert read_urls_file(urls_file) == [
            "https://youtu.be/aaa",
            "https://youtu.be/bbb",
        ]

    def test_strips_surrounding_whitespace(self, tmp_path: Path) -> None:
        urls_file = tmp_path / "urls.txt"
        urls_file.write_text("  https://youtu.be/aaa  \n", encoding="utf-8")

        assert read_urls_file(urls_file) == ["https://youtu.be/aaa"]

    def test_empty_file_yields_no_urls(self, tmp_path: Path) -> None:
        urls_file = tmp_path / "urls.txt"
        urls_file.write_text("", encoding="utf-8")

        assert read_urls_file(urls_file) == []


class TestCollectUrls:
    def test_positional_urls(self) -> None:
        args = build_parser().parse_args(["https://youtu.be/aaa", "https://youtu.be/bbb"])

        assert collect_urls(args) == ["https://youtu.be/aaa", "https://youtu.be/bbb"]

    def test_file_urls_follow_positional_ones(self, tmp_path: Path) -> None:
        urls_file = tmp_path / "urls.txt"
        urls_file.write_text("https://youtu.be/bbb\n", encoding="utf-8")

        args = build_parser().parse_args(["https://youtu.be/aaa", "--file", str(urls_file)])

        assert collect_urls(args) == ["https://youtu.be/aaa", "https://youtu.be/bbb"]

    def test_missing_file_is_reported(self, tmp_path: Path) -> None:
        args = build_parser().parse_args(["--file", str(tmp_path / "nope.txt")])

        with pytest.raises(SystemExit, match="Arquivo não encontrado"):
            collect_urls(args)

    def test_no_input_is_reported(self) -> None:
        args = build_parser().parse_args([])

        with pytest.raises(SystemExit, match="ao menos uma URL"):
            collect_urls(args)


class TestParserDefaults:
    def test_defaults(self) -> None:
        args = build_parser().parse_args(["https://youtu.be/aaa"])

        assert args.audio_only is False
        assert args.quality == "best"
        assert args.audio_quality == "192"
        assert args.no_metadata is False

    def test_invalid_quality_is_rejected(self) -> None:
        with pytest.raises(SystemExit):
            build_parser().parse_args(["https://youtu.be/aaa", "--quality", "4320"])
