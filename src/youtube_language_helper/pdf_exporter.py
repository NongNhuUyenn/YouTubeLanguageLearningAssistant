from pathlib import Path

import markdown
from markdown_pdf import MarkdownPdf, Section


def _read_text(path: Path) -> str:
    if not path.exists():
        return f"\n\n> File not found: `{path.name}`\n\n"
    return path.read_text(encoding="utf-8")


def export_learning_pack(output_dir: Path) -> dict[str, str]:
    files = [
        ("# 1. Transcript gốc", output_dir / "01_transcript.md"),
        ("# 1b. Transcript đã làm sạch", output_dir / "01b_cleaned_transcript.md"),
        ("# 1c. Hỗ trợ đọc tự động", output_dir / "01c_reading_support.md"),
        ("# 2. Script song ngữ và hỗ trợ đọc", output_dir / "02_bilingual_reading_script.md"),
        ("# 3. Từ vựng, mẫu câu và ngữ pháp", output_dir / "03_language_knowledge.md"),
        ("# 4. Bài tập ôn tập", output_dir / "04_exercises.md"),
        ("# 5. Kiểm tra chất lượng", output_dir / "05_quality_check.md"),
    ]

    combined_parts = []
    for title, path in files:
        combined_parts.append(title)
        combined_parts.append("")
        combined_parts.append(_read_text(path))
        combined_parts.append("\n\n---\n\n")

    combined_markdown = "\n".join(combined_parts)

    markdown_path = output_dir / "learning_pack.md"
    html_path = output_dir / "learning_pack.html"
    pdf_path = output_dir / "learning_pack.pdf"

    markdown_path.write_text(combined_markdown, encoding="utf-8")

    html_body = markdown.markdown(
        combined_markdown,
        extensions=["tables", "fenced_code", "toc"],
    )

    html_content = f"""
<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <title>YouTube Language Learning Pack</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            line-height: 1.6;
            max-width: 960px;
            margin: 40px auto;
            padding: 0 20px;
        }}
        h1, h2, h3 {{
            color: #222;
        }}
        code {{
            background: #f2f2f2;
            padding: 2px 4px;
            border-radius: 4px;
        }}
        blockquote {{
            border-left: 4px solid #ccc;
            padding-left: 12px;
            color: #555;
        }}
        table {{
            border-collapse: collapse;
            width: 100%;
        }}
        th, td {{
            border: 1px solid #ddd;
            padding: 8px;
        }}
        th {{
            background: #f7f7f7;
        }}
    </style>
</head>
<body>
{html_body}
</body>
</html>
"""
    html_path.write_text(html_content, encoding="utf-8")

    try:
        pdf = MarkdownPdf(toc_level=2)
        pdf.add_section(Section(combined_markdown))
        pdf.save(str(pdf_path))
    except Exception as exc:
        pdf_path.write_text(
            "PDF export failed.\n\n"
            f"Reason: {exc}\n\n"
            "Please use the generated HTML or Markdown file instead.",
            encoding="utf-8",
        )

    return {
        "markdown_path": str(markdown_path),
        "html_path": str(html_path),
        "pdf_path": str(pdf_path),
    }