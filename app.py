from pathlib import Path

import streamlit as st

from src.youtube_language_helper.crew_runner import run_learning_assistant


st.set_page_config(
    page_title="YouTube Language Learning Assistant",
    page_icon="🎧",
    layout="wide",
)


def read_text(path: str) -> str:
    file_path = Path(path)
    if not file_path.exists():
        return f"Không tìm thấy file: {file_path.name}"
    return file_path.read_text(encoding="utf-8")


def get_level_options(video_language: str) -> list[str]:
    if video_language == "English":
        return ["A1", "A2", "B1", "B2", "C1"]
    if video_language == "Japanese":
        return ["N5", "N4", "N3", "N2", "N1"]
    if video_language == "Chinese":
        return [
            "HSK 1",
            "HSK 2",
            "HSK 3",
            "HSK 4",
            "HSK 5",
            "HSK 6",
            "HSK 7",
            "HSK 8",
            "HSK 9",
        ]
    if video_language == "Korean":
        return [
            "TOPIK 1",
            "TOPIK 2",
            "TOPIK 3",
            "TOPIK 4",
            "TOPIK 5",
            "TOPIK 6",
        ]
    return ["Mới bắt đầu", "Sơ cấp", "Trung cấp", "Cao cấp"]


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


st.title("🎧 Hệ thống đa tác tử hỗ trợ học ngôn ngữ từ video YouTube")

st.write(
    "Nhập đường dẫn video YouTube, chọn ngôn ngữ và trình độ học. "
    "Hệ thống sẽ tạo transcript, script song ngữ có hỗ trợ đọc, kiến thức ngôn ngữ, bài tập và báo cáo chất lượng."
)

youtube_url = st.text_input(
    "Đường dẫn video YouTube",
    placeholder="https://www.youtube.com/watch?v=...",
)

col1, col2, col3 = st.columns(3)

with col1:
    video_language = st.selectbox(
        "Ngôn ngữ chính của video",
        ["Chọn ngôn ngữ", "English", "Japanese", "Chinese", "Korean", "Auto detect"],
    )

with col2:
    learner_level = st.selectbox(
        "Trình độ người học",
        get_level_options(video_language),
    )

with col3:
    learning_goal = st.selectbox(
        "Mục tiêu học",
        [
            "Hiểu nội dung video",
            "Luyện nghe và đọc theo",
            "Học từ vựng và cụm từ",
            "Học mẫu câu và ngữ pháp",
            "Ôn tập bằng bài tập",
        ],
    )

preferred_subtitle_langs = get_subtitle_priority(video_language)

with st.expander("Thông tin cấu hình phụ đề"):
    st.write(
        "Hệ thống sẽ ưu tiên phụ đề theo thứ tự sau. "
        "Nếu video không có phụ đề ở ngôn ngữ đầu tiên, hệ thống sẽ thử các ngôn ngữ tiếp theo."
    )
    st.code(preferred_subtitle_langs)

run_button = st.button("Tạo tài liệu học tập", type="primary")

if run_button:
    if not youtube_url.strip():
        st.error("Vui lòng nhập đường dẫn video YouTube.")
    elif video_language == "Chọn ngôn ngữ":
        st.error("Vui lòng chọn ngôn ngữ chính của video.")
    else:
        with st.spinner("Hệ thống đang xử lý video và tạo tài liệu học tập..."):
            result = run_learning_assistant(
                youtube_url=youtube_url.strip(),
                target_language="Vietnamese",
                learner_level=learner_level,
                video_language=video_language,
                learning_goal=learning_goal,
                preferred_subtitle_langs=preferred_subtitle_langs,
            )

        st.success("Đã tạo xong tài liệu học tập.")

        with st.expander("Thông tin kỹ thuật"):
            st.write(f"Thư mục kết quả: `{result['output_dir']}`")
            st.write(f"Ngôn ngữ video: `{result['video_language']}`")

        tabs = st.tabs(
            [
                "Transcript gốc",
                "Transcript đã làm sạch",
                "Hỗ trợ đọc",
                "Script song ngữ + hỗ trợ đọc",
                "Từ vựng + ngữ pháp",
                "Bài tập",
                "Kiểm tra chất lượng",
                "Tải file",
            ]
        )

        with tabs[0]:
            st.text_area(
                "Transcript gốc có timestamp",
                read_text(result["transcript_path"]),
                height=450,
            )

        with tabs[1]:
            st.text_area(
                "Transcript đã làm sạch và gộp câu",
                read_text(result["cleaned_transcript_path"]),
                height=450,
            )

        with tabs[2]:
            st.text_area(
                "Hỗ trợ đọc tự động từ thư viện chuyên biệt",
                read_text(result["reading_support_path"]),
                height=450,
            )

        with tabs[3]:
            st.markdown(read_text(result["bilingual_reading_path"]))

        with tabs[4]:
            st.markdown(read_text(result["knowledge_path"]))

        with tabs[5]:
            st.markdown(read_text(result["exercises_path"]))
        
        with tabs[6]:
            st.markdown(read_text(result["quality_path"]))

        with tabs[7]:
            st.write("Bạn có thể tải các file kết quả dưới đây.")

            html_path = Path(result["learning_pack_html"])
            md_path = Path(result["learning_pack_md"])
            pdf_path = Path(result["learning_pack_pdf"])

            if md_path.exists():
                st.download_button(
                    "Tải Markdown",
                    data=md_path.read_text(encoding="utf-8"),
                    file_name="learning_pack.md",
                    mime="text/markdown",
                )

            if html_path.exists():
                st.download_button(
                    "Tải HTML",
                    data=html_path.read_text(encoding="utf-8"),
                    file_name="learning_pack.html",
                    mime="text/html",
                )

            if pdf_path.exists():
                st.download_button(
                    "Tải PDF",
                    data=pdf_path.read_bytes(),
                    file_name="learning_pack.pdf",
                    mime="application/pdf",
                )