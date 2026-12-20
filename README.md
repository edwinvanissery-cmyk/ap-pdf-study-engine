# ⚡ AP PDF Study Engine

A multimodal AI study tool that turns digital or scanned textbook PDFs (such as AMSCO AP guides) into structured key takeaways, AP-style practice questions (MCQs + SAQs), and downloadable, formatted **PDF** and **DOCX** study sheets.

Includes both a **cloud-hosted Streamlit web app** and a **Windows desktop hotkey utility**.

## Features
- **Multimodal PDF & OCR Support:** Uses `gemini-3.5-flash-lite` to read both selectable digital text and scanned textbook pages.
- **Multiple Study Modes:** Generate 5 high-impact key takeaways, AP-style MCQs/SAQs with answer keys, or plain-English breakdowns.
- **Styled Document Exports:** Converts generated notes into formatted **PDF** study sheets (via `fpdf2`) or **DOCX** files (via `python-docx`) ready for Google Docs and Word.
- **Server-Side Rate Limiting & Secrets Management:** Implements a refresh-proof hourly usage pool, VIP passcode override, and environment-based credentials (`.env` / Streamlit Secrets).
- **Desktop Background Watcher (`summarizer.py`):** Optional Windows utility using `watchdog` and global hotkeys (`Ctrl + Alt + S`) to summarize newly downloaded or active Chrome PDFs in a dark-mode `tkinter` popup.

## Tech Stack
- **Language:** Python 3
- **AI & Document Processing:** Google GenAI SDK (`gemini-3.5-flash-lite`), `fpdf2`, `python-docx`, `pypdf`
- **Web & Desktop UI:** Streamlit, `tkinter`, `watchdog`, `keyboard`

## Local Setup
1. Clone the repository and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Create a `.env` file in the root directory:
   ```env
   GEMINI_API_KEY=your_api_key_here
   VIP_PASSCODE=your_optional_admin_passcode
   ```
3. Run the web app locally:
   ```bash
   streamlit run app.py
   ```
   *(Or run `python summarizer.py` for the Windows background desktop hotkey tool.)*
