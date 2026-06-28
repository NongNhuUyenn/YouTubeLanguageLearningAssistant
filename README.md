# YouTube Language Learning Assistant

Hệ thống đa tác tử hỗ trợ học ngôn ngữ từ video YouTube.

## Chức năng chính

- Lấy script đầy đủ từ YouTube bằng phụ đề hoặc auto-caption
- Hỗ trợ tiếng Anh, Việt, Nhật, Hàn, Trung nếu video có caption
- Tạo bản song ngữ cho người Việt học
- Giải thích từ vựng
- Giải thích mẫu câu và ngữ pháp
- Sinh bài tập ôn tập dựa trên nội dung video
- Có giao diện demo bằng Streamlit
- Xuất tài liệu Markdown, HTML và PDF

## Cài đặt

```powershell
py -3.10 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
notepad .env