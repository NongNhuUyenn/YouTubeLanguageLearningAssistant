import os
import re
from datetime import datetime
from pathlib import Path

from crewai import Crew, Process

from .agents import build_agents
from .pdf_exporter import export_learning_pack
from .tasks import build_learning_tasks, build_preprocess_tasks
from .tools.reading_support import annotate_cleaned_transcript


def _read_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")

def _extract_subtitle_language(raw_transcript: str) -> str:
    match = re.search(r"Detected subtitle language:\s*`([^`]+)`", raw_transcript)
    if not match:
        return ""
    return match.group(1).strip()


def _map_subtitle_code_to_video_language(subtitle_code: str) -> str:
    code = subtitle_code.lower()

    if code.startswith("ja"):
        return "Japanese"

    if code.startswith("zh"):
        return "Chinese"

    if code.startswith("ko"):
        return "Korean"

    if code.startswith("en"):
        return "English"

    return "Auto detect"





def run_learning_assistant(
    youtube_url: str,
    target_language: str = "Vietnamese",
    learner_level: str = "Sơ cấp",
    video_language: str = "Auto detect",
    learning_goal: str = "Hiểu nội dung và học từ vựng",
    preferred_subtitle_langs: str | None = None,
) -> dict[str, str]:
    if preferred_subtitle_langs:
        os.environ["PREFERRED_SUBTITLE_LANGS"] = preferred_subtitle_langs

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path("outputs") / timestamp
    output_dir.mkdir(parents=True, exist_ok=True)

    agents = build_agents()

    preprocess_tasks = build_preprocess_tasks(
        agents=agents,
        output_dir=output_dir,
    )

    preprocess_crew = Crew(
        agents=[
            agents["transcript"],
            agents["normalization"],
        ],
        tasks=[
            preprocess_tasks["transcript"],
            preprocess_tasks["normalization"],
        ],
        process=Process.sequential,
        verbose=True,
    )

    preprocess_crew.kickoff(
        inputs={
            "youtube_url": youtube_url,
        }
    )

    cleaned_transcript_path = output_dir / "01b_cleaned_transcript.md"
    cleaned_transcript = _read_text(cleaned_transcript_path)

    raw_transcript = _read_text(output_dir / "01_transcript.md")
    subtitle_code = _extract_subtitle_language(raw_transcript)

    effective_video_language = video_language
    if video_language == "Auto detect":
        effective_video_language = _map_subtitle_code_to_video_language(subtitle_code)


    annotated_transcript = annotate_cleaned_transcript(
        cleaned_transcript=cleaned_transcript,
        video_language=effective_video_language,
        learner_level=learner_level,
    )

    reading_support_path = output_dir / "01c_reading_support.md"
    reading_support_path.write_text(annotated_transcript, encoding="utf-8")

    learning_tasks = build_learning_tasks(
        agents=agents,
        output_dir=output_dir,
        target_language=target_language,
        learner_level=learner_level,
        video_language=effective_video_language,
        learning_goal=learning_goal,
        annotated_transcript=annotated_transcript,
    )

    learning_crew = Crew(
        agents=[
            agents["bilingual_reading"],
            agents["knowledge"],
            agents["exercise"],
            agents["quality"],
        ],
        tasks=[
            learning_tasks["bilingual_reading"],
            learning_tasks["knowledge"],
            learning_tasks["exercise"],
            learning_tasks["quality"],
        ],
        process=Process.sequential,
        verbose=True,
    )

    learning_crew.kickoff()

    exported = export_learning_pack(output_dir)

    return {
        "output_dir": str(output_dir),
        "transcript_path": str(output_dir / "01_transcript.md"),
        "cleaned_transcript_path": str(output_dir / "01b_cleaned_transcript.md"),
        "reading_support_path": str(output_dir / "01c_reading_support.md"),
        "bilingual_reading_path": str(output_dir / "02_bilingual_reading_script.md"),
        "knowledge_path": str(output_dir / "03_language_knowledge.md"),
        "exercises_path": str(output_dir / "04_exercises.md"),
        "quality_path": str(output_dir / "05_quality_check.md"),
        "learning_pack_md": exported["markdown_path"],
        "learning_pack_html": exported["html_path"],
        "learning_pack_pdf": exported["pdf_path"],
        "video_language": effective_video_language,
    }