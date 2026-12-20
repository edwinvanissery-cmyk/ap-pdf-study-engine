# Chrome AI PDF Summarizer

A lightweight Windows desktop utility that detects newly downloaded PDFs or summarizes active Chrome PDF tabs on demand via a global hotkey (`Ctrl + Alt + S`), displaying formatted key takeaways in a dark-mode popup.

## Features
- **Automatic Folder Monitoring:** Watches `Downloads` for newly saved PDFs using `watchdog`.
- **Global Hotkey (`Ctrl + Alt + S`):** Captures active Chrome PDF URLs/paths via clipboard automation.
- **Multimodal OCR Support:** Uses `gemini-3.5-flash-lite` to read both digital text and scanned textbook pages.
- **Clean Dark-Mode UI:** Built with `tkinter`, featuring rich Markdown bold rendering and one-click clipboard copy.

## Setup
1. Install dependencies:
   `pip install pypdf google-genai watchdog keyboard pyperclip python-dotenv`
2. Create a `.env` file in the root directory and add your API key:
   `GEMINI_API_KEY=your_api_key_here`
3. Run `python summarizer.py`.
