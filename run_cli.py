import argparse

from src.youtube_language_helper.crew_runner import run_learning_assistant


def get_subtitle_priority(video_language: str) -> str:
    if video_language == "English":
        return "en,vi,ja-orig,ja,ko,zh-Hans,zh-Hant,zh"
    if video_language == "Japanese":
        return "ja-orig,ja,en,vi,ko,zh-Hans,zh-Hant,zh"
    if video_language == "Chinese":
        return "zh-Hans,zh-Hant,zh,zh-CN,zh-TW,en,vi,ja,ko"
    if video_language == "Korean":
        return "ko,en,vi,ja,zh-Hans,zh-Hant,zh"
    return "en,vi,ja-orig,ja,ko,zh-Hans,zh-Hant,zh,zh-CN,zh-TW"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Multi-Agent YouTube Language Learning Assistant"
    )
    parser.add_argument("--url", required=True, help="YouTube video URL")
    parser.add_argument(
        "--video-language",
        default="Auto detect",
        choices=["Auto detect", "English", "Japanese", "Chinese", "Korean"],
        help="Main language of the video",
    )
    parser.add_argument(
        "--learner-level",
        default="Sơ cấp",
        help="Learner level, e.g. A1, B1, N5, HSK 2, TOPIK 1, Sơ cấp",
    )
    parser.add_argument(
        "--learning-goal",
        default="Hiểu nội dung và học từ vựng",
        help="Learning goal",
    )
    parser.add_argument(
        "--target-language",
        default="Vietnamese",
        help="Explanation language",
    )

    args = parser.parse_args()

    preferred_subtitle_langs = get_subtitle_priority(args.video_language)

    result = run_learning_assistant(
        youtube_url=args.url,
        target_language=args.target_language,
        learner_level=args.learner_level,
        video_language=args.video_language,
        learning_goal=args.learning_goal,
        preferred_subtitle_langs=preferred_subtitle_langs,
    )

    print("\nDone. Output files:")
    for key, value in result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()