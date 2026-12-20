import os
import time
import urllib.request
import tempfile
import threading
import tkinter as tk
from tkinter import messagebox, scrolledtext
import keyboard
import pyperclip
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from google import genai

from dotenv import load_dotenv
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=API_KEY)
DOWNLOADS_FOLDER = os.path.join(os.path.expanduser("~"), "Downloads")
is_busy = False  # Prevents infinite loops!

def summarize_pdf(pdf_path):
    """Uploads any PDF and asks Gemini for clean, structured bullet points."""
    with open(pdf_path, "rb") as f:
        uploaded_pdf = client.files.upload(
            file=f,
            config={"mime_type": "application/pdf"}
        )
    prompt = (
        "Summarize this document into 5 clear, high-impact study bullet points. "
        "Format EVERY bullet strictly like this:\n"
        "- **Short Topic Title:** Clear, concise 1-2 sentence explanation.\n"
        "Do not add any intro or outro text."
    )
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=[uploaded_pdf, prompt]
    )
    client.files.delete(name=uploaded_pdf.name)
    return response.text

def show_summary_popup(title, summary):
    """Displays a modern dark-mode summary window with formatted bold text and a Copy button."""
    BG_MAIN = "#121318"
    BG_CARD = "#1B1D26"
    ACCENT = "#7C9CFF"
    TEXT_PRIMARY = "#ECEEF4"
    TEXT_MUTED = "#9AA0B4"

    window = tk.Tk()
    window.title("AI PDF Summary")
    window.geometry("680x480")
    window.configure(bg=BG_MAIN)
    window.attributes("-topmost", True)

    # Header bar
    header = tk.Frame(window, bg=BG_MAIN, padx=22, pady=16)
    header.pack(fill=tk.X)

    tk.Label(
        header, text="✨ KEY TAKEAWAYS", font=("Segoe UI", 9, "bold"),
        fg=ACCENT, bg=BG_MAIN
    ).pack(anchor="w")

    tk.Label(
        header, text=title, font=("Segoe UI", 14, "bold"),
        fg=TEXT_PRIMARY, bg=BG_MAIN
    ).pack(anchor="w", pady=(2, 0))

    # Main summary card
    card = tk.Frame(window, bg=BG_CARD, padx=18, pady=16, highlightthickness=1, highlightbackground="#2A2D3D")
    card.pack(expand=True, fill=tk.BOTH, padx=22, pady=(0, 14))

    text_box = tk.Text(
        card, wrap=tk.WORD, bg=BG_CARD, fg=TEXT_PRIMARY,
        font=("Segoe UI", 11), bd=0, highlightthickness=0,
        spacing1=6, spacing3=8, cursor="arrow"
    )
    text_box.pack(expand=True, fill=tk.BOTH)

    # Define rich text styles (bold titles + clean bullets)
    text_box.tag_configure("bullet", foreground=ACCENT, font=("Segoe UI", 12, "bold"))
    text_box.tag_configure("bold", foreground="#FFFFFF", font=("Segoe UI", 11, "bold"))
    text_box.tag_configure("body", foreground=TEXT_PRIMARY, font=("Segoe UI", 11))

    # Parse markdown bullets so **bold** actually renders bold without ugly asterisks
    for line in summary.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith(("-", "*")):
            line = line[1:].strip()
            text_box.insert(tk.END, "•  ", "bullet")

        # Split by ** to style bold segments cleanly
        parts = line.split("**")
        for idx, part in enumerate(parts):
            tag = "bold" if idx % 2 == 1 else "body"
            text_box.insert(tk.END, part, tag)
        text_box.insert(tk.END, "\n")

    text_box.config(state=tk.DISABLED)

    # Bottom action bar with Copy & Close buttons
    footer = tk.Frame(window, bg=BG_MAIN, padx=22, pady=12)
    footer.pack(fill=tk.X)

    def copy_to_clipboard():
        clean_text = summary.replace("**", "")
        pyperclip.copy(clean_text)
        copy_btn.config(text="✓ Copied!", bg="#2E7D5B")
        window.after(1500, lambda: copy_btn.config(text="Copy Summary", bg=ACCENT))

    copy_btn = tk.Button(
        footer, text="Copy Summary", command=copy_to_clipboard,
        bg=ACCENT, fg="#0E1016", font=("Segoe UI", 10, "bold"),
        bd=0, padx=16, pady=8, cursor="hand2"
    )
    copy_btn.pack(side=tk.LEFT)

    close_btn = tk.Button(
        footer, text="Close", command=window.destroy,
        bg="#262936", fg=TEXT_MUTED, font=("Segoe UI", 10),
        bd=0, padx=16, pady=8, cursor="hand2"
    )
    close_btn.pack(side=tk.RIGHT)

    window.mainloop()

def run_hotkey_workflow():
    """Runs once per hotkey press—never loops."""
    global is_busy
    if is_busy:
        return
    is_busy = True

    status_win = tk.Tk()
    status_win.title("AI Summarizer")
    status_win.geometry("360x110+40+40")
    status_win.attributes("-topmost", True)
    
    label = tk.Label(status_win, text="Grabbing PDF from Chrome...", font=("Segoe UI", 11, "bold"), pady=25)
    label.pack()
    status_win.update()

    try:
        time.sleep(0.35)
        pyperclip.copy("")
        keyboard.send("ctrl+l")
        time.sleep(0.2)
        keyboard.send("ctrl+c")
        time.sleep(0.2)
        url = pyperclip.paste().strip()
        print(f"Captured URL: {url}")

        if not url:
            raise ValueError("Clipboard was empty—click inside Chrome first!")

        if url.startswith("file:///"):
            local_path = urllib.request.unquote(url.replace("file:///", "")).replace("/", "\\")
            title = os.path.basename(local_path)
            label.config(text=f"Summarizing {title}...\n(Takes ~3-5 seconds)")
            status_win.update()
            summary = summarize_pdf(local_path)
        elif url.startswith("http"):
            title = "Web PDF"
            label.config(text="Downloading & reading PDF...\n(Takes ~3-5 seconds)")
            status_win.update()
            temp_file = os.path.join(tempfile.gettempdir(), "temp_chrome_pdf.pdf")
            try:
                urllib.request.urlretrieve(url, temp_file)
                summary = summarize_pdf(temp_file)
            except urllib.error.HTTPError as http_err:
                if http_err.code in (401, 403):
                    raise PermissionError(
                        "This PDF is behind a login wall!\n\n"
                        "Click Chrome's Download icon (top-left) once—the script will automatically detect and summarize it as soon as it saves."
                    )
                raise
        else:
            raise ValueError(f"Not a valid PDF URL:\n{url}")


        status_win.destroy()
        show_summary_popup(title, summary)

    except Exception as e:
        status_win.destroy()
        show_summary_popup("Error Reading PDF", f"Something blocked the read:\n\n{e}")
    finally:
        is_busy = False

def summarize_open_chrome_pdf():
    threading.Thread(target=run_hotkey_workflow, daemon=True).start()

class PDFWatcher(FileSystemEventHandler):
    """Automatically catches any PDF you download into your Downloads folder."""
    def handle_pdf(self, file_path):
        global is_busy
        if is_busy or not file_path.lower().endswith(".pdf") or not os.path.exists(file_path):
            return
        is_busy = True
        try:
            time.sleep(1)
            filename = os.path.basename(file_path)
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            ask = messagebox.askyesno("PDF Detected!", f"Summarize '{filename}' with key points?")
            root.destroy()

            if ask:
                summary = summarize_pdf(file_path)
                show_summary_popup(filename, summary)
        finally:
            is_busy = False

    def on_created(self, event):
        if not event.is_directory:
            self.handle_pdf(event.src_path)

    def on_moved(self, event):
        if not event.is_directory:
            self.handle_pdf(event.dest_path)

if __name__ == "__main__":
    print(f"Ready! Watching {DOWNLOADS_FOLDER} AND listening for Ctrl+Alt+S...")
    keyboard.add_hotkey("ctrl+alt+s", summarize_open_chrome_pdf)
    
    observer = Observer()
    observer.schedule(PDFWatcher(), DOWNLOADS_FOLDER, recursive=False)
    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
