import re
from typing import Optional

def contains_han_characters(text: str) -> bool:
    """
    Detect CJK Han characters.

    These characters can appear in both Chinese and Japanese.
    Do not use this function alone to decide that the text is Chinese.
    """
    return any("\u4e00" <= char <= "\u9fff" for char in text)

def contains_japanese_kana(text: str) -> bool:
    return any(
        "\u3040" <= char <= "\u309f" or "\u30a0" <= char <= "\u30ff"
        for char in text
    )


def contains_hangul(text: str) -> bool:
    return any("\uac00" <= char <= "\ud7af" for char in text)


def normalize_video_language(video_language: str) -> str:
    lang = video_language.lower()

    if "chinese" in lang or "zh" in lang or "trung" in lang:
        return "Chinese"

    if "japanese" in lang or "ja" in lang or "nhật" in lang:
        return "Japanese"

    if "korean" in lang or "ko" in lang or "hàn" in lang:
        return "Korean"

    if "english" in lang or "en" in lang or "anh" in lang:
        return "English"

    if "auto" in lang or "detect" in lang or "tự động" in lang:
        return "Auto detect"

    return "Unknown"

def detect_language_from_text_conservative(text: str) -> str:
    """
    Conservative fallback detection.

    This function is only used when the user chooses Auto detect
    and no subtitle language code is available.
    """
    if contains_hangul(text):
        return "Korean"

    if contains_japanese_kana(text):
        return "Japanese"

    if contains_han_characters(text):
        return "Unknown-Han"

    return "English"



def katakana_to_hiragana(text: str) -> str:
    result = []
    for char in text:
        code = ord(char)
        if 0x30A1 <= code <= 0x30F6:
            result.append(chr(code - 0x60))
        else:
            result.append(char)
    return "".join(result)


def kana_to_romaji(kana_text: str) -> str:
    """
    Convert Japanese kana reading into romaji.

    This function does not analyze Japanese text by itself.
    It only romanizes kana/pronunciation text that was already produced
    by fugashi + UniDic.
    """
    try:
        import pykakasi
    except ImportError:
        return ""

    kakasi = pykakasi.kakasi()
    result = kakasi.convert(kana_text)
    return " ".join(
        item.get("hepburn", "")
        for item in result
        if item.get("hepburn")
    )


def add_chinese_pinyin(text: str) -> str:
    try:
        from pypinyin import Style, lazy_pinyin
    except ImportError:
        return "Pinyin: chưa cài pypinyin"

    pinyin_text = " ".join(lazy_pinyin(text, style=Style.TONE))
    return f"Pinyin: {pinyin_text}"


def add_japanese_reading(text: str, learner_level: str = "") -> str:
    """
    Generate Japanese reading support for learners.

    Main learner-facing reading:
    - pykakasi creates friendly furigana/romaji such as:
      私（わたし）, 日本語（にほんご）, 勉強（べんきょう）

    Pronunciation correction:
    - fugashi + UniDic is used only to detect special pronunciation cases:
      こんにちは -> こんにちわ / konnichiwa
      は as particle -> わ / wa
      を as particle -> お / o
      へ as particle -> え / e
    """
    beginner_markers = ["mới", "sơ", "beginner", "n5", "n4"]
    is_beginner = any(marker in learner_level.lower() for marker in beginner_markers)

    try:
        import pykakasi
    except ImportError:
        return "Cách đọc: chưa cài pykakasi"

    try:
        kakasi = pykakasi.kakasi()
        kakasi_result = kakasi.convert(text)

        reading_parts = []
        romaji_pairs = []

        for item in kakasi_result:
            original = item.get("orig", "")
            hira = item.get("hira", "")
            hepburn = item.get("hepburn", "")

            if contains_han_characters(original) and hira and hira != original:
                reading_parts.append(f"{original}（{hira}）")
            else:
                reading_parts.append(original)

            if hepburn:
                romaji_pairs.append((original, hepburn))
            else:
                romaji_pairs.append((original, original))

        reading_text = "".join(reading_parts)

        pronunciation_override = {}
        pronunciation_notes = []
        used_fugashi = False

        try:
            from fugashi import Tagger

            tagger = Tagger()
            used_fugashi = True

            for word in tagger(text):
                surface = word.surface
                feature = word.feature

                kana = getattr(feature, "kana", "") or ""
                pron = getattr(feature, "pron", "") or ""
                pos1 = getattr(feature, "pos1", "") or ""

                kana_hira = katakana_to_hiragana(kana)
                pron_hira = katakana_to_hiragana(pron)

                if not pron_hira:
                    continue

                pron_romaji = kana_to_romaji(pron_hira)

                if surface == "こんにちは":
                    pronunciation_override[surface] = pron_romaji
                    pronunciation_notes.append(
                        f"{surface} đọc gần đúng là {pron_hira} ({pron_romaji})"
                    )
                    continue

                if pos1 == "助詞" and surface in {"は", "へ", "を"}:
                    pronunciation_override[surface] = pron_romaji
                    pronunciation_notes.append(
                        f"{surface} là trợ từ, đọc là {pron_hira} ({pron_romaji})"
                    )
                    continue

                # Only add notes for kana-only words whose written reading and pronunciation differ.
                # Avoid noisy technical notes like 勉強 -> べんきょー for beginner output.
                if (
                    kana
                    and pron
                    and kana != pron
                    and not contains_han_characters(surface)
                    and surface not in {"。", "、", ".", ",", "!", "?", "！", "？"}
                ):
                    pronunciation_override[surface] = pron_romaji
                    pronunciation_notes.append(
                        f"{surface} đọc gần đúng là {pron_hira} ({pron_romaji})"
                    )

        except Exception:
            used_fugashi = False

        romaji_parts = []
        for original, hepburn in romaji_pairs:
            romaji_parts.append(pronunciation_override.get(original, hepburn))

        romaji_text = " ".join(part for part in romaji_parts if part)

        output = f"Cách đọc: {reading_text}"

        if is_beginner and romaji_text:
            output += f"\nRomaji tham khảo: {romaji_text}"

        if pronunciation_notes:
            unique_notes = []
            for note in pronunciation_notes:
                if note not in unique_notes:
                    unique_notes.append(note)

            output += "\nGhi chú phát âm: " + "; ".join(unique_notes)

        if used_fugashi:
            output += "\nNguồn hỗ trợ đọc: pykakasi tạo cách đọc dễ học; fugashi + UniDic kiểm tra phát âm đặc biệt"
        else:
            output += "\nNguồn hỗ trợ đọc: pykakasi; chưa dùng được fugashi + UniDic"

        return output

    except Exception as exc:
        return f"Cách đọc: không tạo được tự động ({exc})"


def add_korean_reading(text: str, learner_level: str = "") -> str:
    beginner_markers = ["mới", "sơ", "beginner", "topik 1", "topik 2"]
    is_beginner = any(marker in learner_level.lower() for marker in beginner_markers)

    if not is_beginner:
        return "Hỗ trợ đọc: Hangul đã là hệ chữ biểu âm; chỉ thêm ghi chú phát âm khi cần."

    try:
        from hangul_romanize import Transliter
        from hangul_romanize.rule import academic
    except ImportError:
        return "Romanization: chưa cài hangul-romanize"

    try:
        transliter = Transliter(academic)
        romanized = transliter.translit(text)
        return f"Romanization tham khảo: {romanized}"
    except Exception as exc:
        return f"Romanization: không tạo được tự động ({exc})"


def add_english_reading_note(text: str) -> str:
    return (
        "Hỗ trợ đọc: không phiên âm toàn câu; chỉ nên ghi chú trọng âm, nối âm "
        "hoặc từ khó trong bước giải thích bằng LLM."
    )


def generate_reading_support(
    text: str,
    video_language: str,
    learner_level: str = "",
) -> str:
    language = normalize_video_language(video_language)

    if language == "Auto detect":
        language = detect_language_from_text_conservative(text)

    if language == "Chinese":
        return add_chinese_pinyin(text)

    if language == "Japanese":
        return add_japanese_reading(text, learner_level)

    if language == "Korean":
        return add_korean_reading(text, learner_level)

    if language == "English":
        return add_english_reading_note(text)

    if language == "Unknown-Han":
        return (
            "Hỗ trợ đọc: câu này chỉ chứa chữ Hán/Han characters nên không thể xác định chắc "
            "là tiếng Trung hay tiếng Nhật. Cần chọn rõ ngôn ngữ video là Chinese hoặc Japanese."
        )

    return "Hỗ trợ đọc: ngôn ngữ chưa xác định, cần chọn rõ ngôn ngữ video."




def annotate_cleaned_transcript(
    cleaned_transcript: str,
    video_language: str,
    learner_level: str = "",
) -> str:
    lines = cleaned_transcript.splitlines()
    output_lines = []

    timestamp_pattern = re.compile(r"^\s*[-*]?\s*(\[[0-9:.]+\])\s*(.*)$")

    for line in lines:
        match = timestamp_pattern.match(line)
        if not match:
            output_lines.append(line)
            continue

        timestamp = match.group(1)
        sentence = match.group(2).strip()

        if not sentence:
            output_lines.append(line)
            continue

        if "[UNCERTAIN]" in sentence:
            output_lines.append(f"{timestamp} {sentence}")
            output_lines.append("Hỗ trợ đọc: bỏ qua vì dòng này không chắc chắn.")
            continue

        reading = generate_reading_support(
            text=sentence,
            video_language=video_language,
            learner_level=learner_level,
        )

        output_lines.append(f"{timestamp} {sentence}")
        output_lines.append(reading)
        output_lines.append("")

    return "\n".join(output_lines)