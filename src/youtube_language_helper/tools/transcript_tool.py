import os
import re
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from crewai.tools import BaseTool
from yt_dlp import YoutubeDL


class TranscriptTool(BaseTool):
    name: str = "youtube_transcript_tool"
    description: str = (
        "Extract full timestamped transcript from a YouTube video using subtitles "
        "or automatic captions. Supports English, Vietnamese, Japanese, Korean, "
        "and Chinese when captions are available."
    )

    def _extract_video_id(self, url: str) -> str:
        parsed = urlparse(url)

        if parsed.netloc == "youtu.be":
            return parsed.path.strip("/")

        if "youtube.com" in parsed.netloc:
            query = parse_qs(parsed.query)
            if "v" in query:
                return query["v"][0]

        return url.strip()

    def _get_preferred_languages(self) -> list[str]:
        raw = os.getenv(
            "PREFERRED_SUBTITLE_LANGS",
            "en,vi,ja-orig,ja,ko,zh-Hans,zh-Hant,zh,zh-CN,zh-TW",
        )
        return [lang.strip() for lang in raw.split(",") if lang.strip()]

    def _get_available_subtitle_languages(self, video_url: str) -> tuple[dict, dict]:
        ydl_opts = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
        }

        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(video_url, download=False)

        manual_subs = info.get("subtitles", {}) or {}
        auto_subs = info.get("automatic_captions", {}) or {}

        return manual_subs, auto_subs

    def _select_candidate_languages(self, manual_subs: dict, auto_subs: dict) -> list[str]:
        preferred = self._get_preferred_languages()
        available = set(manual_subs.keys()) | set(auto_subs.keys())

        candidates = []

        for lang in preferred:
            if lang in available and lang not in candidates:
                candidates.append(lang)

        for lang in preferred:
            prefix = lang.split("-")[0]
            for available_lang in available:
                if available_lang.startswith(prefix) and available_lang not in candidates:
                    candidates.append(available_lang)

        return candidates

    def _clean_text_line(self, line: str) -> str:
        line = re.sub(r"<[^>]+>", "", line)
        line = re.sub(r"\s+", " ", line).strip()
        return line

    def _parse_vtt_with_timestamps(self, vtt_text: str) -> list[dict]:
        segments = []
        current_start = None
        current_lines = []

        def flush_segment():
            nonlocal current_start, current_lines

            if current_start and current_lines:
                text = " ".join(current_lines)
                text = self._clean_text_line(text)

                if text:
                    if not segments or segments[-1]["text"] != text:
                        segments.append(
                            {
                                "start": current_start,
                                "text": text,
                            }
                        )

            current_start = None
            current_lines = []

        for raw_line in vtt_text.splitlines():
            line = raw_line.strip()

            if not line:
                flush_segment()
                continue

            if line.startswith("WEBVTT"):
                continue

            if line.startswith("Kind:") or line.startswith("Language:"):
                continue

            if line.isdigit():
                continue

            if "-->" in line:
                flush_segment()
                current_start = line.split("-->")[0].strip()
                continue

            clean_line = self._clean_text_line(line)

            if clean_line:
                current_lines.append(clean_line)

        flush_segment()
        return segments

    def _format_segments_as_markdown(self, lang: str, segments: list[dict]) -> str:
        lines = [
            f"# Full Transcript",
            "",
            f"Detected subtitle language: `{lang}`",
            "",
        ]

        for segment in segments:
            lines.append(f"[{segment['start']}] {segment['text']}")

        return "\n".join(lines)

    def _download_one_language(self, video_url: str, lang: str) -> str:
        with tempfile.TemporaryDirectory() as tmpdir:
            output_template = os.path.join(tmpdir, "subtitle.%(ext)s")

            ydl_opts = {
                "skip_download": True,
                "writesubtitles": True,
                "writeautomaticsub": True,
                "subtitleslangs": [lang],
                "subtitlesformat": "vtt",
                "outtmpl": output_template,
                "quiet": True,
                "no_warnings": True,
            }

            with YoutubeDL(ydl_opts) as ydl:
                ydl.download([video_url])

            subtitle_files = list(Path(tmpdir).glob("*.vtt"))

            if not subtitle_files:
                raise RuntimeError(f"No VTT subtitle file downloaded for language: {lang}")

            vtt_text = subtitle_files[0].read_text(encoding="utf-8", errors="ignore")
            segments = self._parse_vtt_with_timestamps(vtt_text)

            if not segments:
                raise RuntimeError(f"Subtitle file is empty after parsing for language: {lang}")

            return self._format_segments_as_markdown(lang, segments)

    def _run(self, url: str) -> str:
        try:
            video_id = self._extract_video_id(url)
            video_url = f"https://www.youtube.com/watch?v={video_id}"

            manual_subs, auto_subs = self._get_available_subtitle_languages(video_url)
            candidates = self._select_candidate_languages(manual_subs, auto_subs)

            if not candidates:
                available = sorted(set(manual_subs.keys()) | set(auto_subs.keys()))
                return (
                    "Error: No preferred subtitle language was found. "
                    f"Available subtitle languages: {available}"
                )

            errors = []

            for lang in candidates:
                try:
                    return self._download_one_language(video_url, lang)
                except Exception as e:
                    errors.append(f"{lang}: {str(e)}")
                    continue

            return "Error: Failed to download subtitles. Details: " + " | ".join(errors)

        except Exception as e:
            return f"Error: {str(e)}"