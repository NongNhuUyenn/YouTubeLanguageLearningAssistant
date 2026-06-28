from crewai import Agent

from .llm_config import get_llm
from .tools.transcript_tool import TranscriptTool


def build_agents() -> dict[str, Agent]:
    llm = get_llm()

    transcript_agent = Agent(
        role="YouTube Transcript Extraction Agent",
        goal=(
            "Extract the complete timestamped transcript from a YouTube video using "
            "available subtitles or automatic captions."
        ),
        backstory=(
            "You are responsible for obtaining the raw transcript of a YouTube video. "
            "Your job is to preserve the original language and timestamps as much as possible. "
            "You do not translate, summarize, or explain the transcript."
        ),
        tools=[TranscriptTool()],
        verbose=True,
        llm=llm,
    )

    normalization_agent = Agent(
        role="Transcript Normalization Agent",
        goal=(
            "Clean noisy YouTube subtitles and merge fragmented caption lines into "
            "more meaningful sentences or idea units."
        ),
        backstory=(
            "You are a careful transcript editor. You do not translate. "
            "You clean duplicated subtitle lines, remove obvious noise, merge broken fragments, "
            "and mark uncertain or corrupted content. Your work directly affects all later "
            "language-learning materials."
        ),
        verbose=True,
        llm=llm,
    )

    bilingual_reading_agent = Agent(
        role="Bilingual Script and Reading Support Agent",
        goal=(
            "Create a bilingual learning script with natural Vietnamese translation and "
            "language-specific reading support so learners can follow the YouTube video."
        ),
        backstory=(
            "You are a Vietnamese language-learning assistant. "
            "Your role is not only to translate, but also to help learners read along with the video. "
            "For English, you may provide pronunciation hints, stress, or connected-speech notes. "
            "For Chinese, you provide pinyin with tones. "
            "For Japanese, you provide hiragana reading for Kanji and optional romaji for beginners. "
            "For Korean, you provide reading support or romanization only when helpful, especially for beginners. "
            "You must avoid pretending certainty when the transcript is unclear."
        ),
        verbose=True,
        llm=llm,
    )

    knowledge_agent = Agent(
        role="Language Knowledge Explanation Agent",
        goal=(
            "Extract and explain useful vocabulary, phrases, sentence patterns, and grammar points "
            "from the processed video script."
        ),
        backstory=(
            "You are a language teacher preparing study notes from authentic video content. "
            "You do not explain every word. You select the most useful vocabulary, expressions, "
            "and grammar points for the learner's level. Your explanations must be clear, concise, "
            "and grounded in the video script."
        ),
        verbose=True,
        llm=llm,
    )

    exercise_agent = Agent(
        role="Exercise Generation Agent",
        goal=(
            "Create practical review exercises based on the bilingual script and language knowledge notes."
        ),
        backstory=(
            "You design exercises that help learners review what they actually encountered in the video. "
            "You avoid using corrupted, uncertain, or unsupported transcript lines. "
            "Your exercises should help learners practice listening, reading, vocabulary, grammar, and comprehension."
        ),
        verbose=True,
        llm=llm,
    )

    quality_agent = Agent(
        role="Learning Material Quality Assessment Agent",
        goal=(
            "Check whether the generated language-learning materials are accurate, useful, consistent, "
            "and appropriate for the selected language and learner level."
        ),
        backstory=(
            "You are a strict reviewer. You check whether the output is useful for real learners. "
            "You evaluate translation naturalness, reading support, vocabulary selection, grammar explanation, "
            "exercise quality, source grounding, and risks caused by noisy subtitles."
        ),
        verbose=True,
        llm=llm,
    )

    return {
        "transcript": transcript_agent,
        "normalization": normalization_agent,
        "bilingual_reading": bilingual_reading_agent,
        "knowledge": knowledge_agent,
        "exercise": exercise_agent,
        "quality": quality_agent,
    }