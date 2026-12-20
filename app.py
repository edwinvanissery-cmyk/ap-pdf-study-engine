import os
import io
import time
import tempfile
import streamlit as st
from dotenv import load_dotenv
from google import genai
from fpdf import FPDF
from docx import Document

# Load private keys from .env locally or Streamlit Secrets in the cloud
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
VIP_PASSCODE = os.getenv("VIP_PASSCODE")

st.set_page_config(page_title="AP PDF Study Engine", page_icon="⚡", layout="centered")

# Global server-side limiter (survives page refreshes across all visitors)
@st.cache_resource
def get_global_limiter():
    return {"count": 0, "reset_time": time.time() + 3600}

limiter = get_global_limiter()
if time.time() > limiter["reset_time"]:
    limiter["count"] = 0
    limiter["reset_time"] = time.time() + 3600

# Secret VIP bypass in the sidebar
with st.sidebar.expander("Admin Access"):
    vip_code = st.text_input("Passcode", type="password")
is_vip = bool(VIP_PASSCODE and vip_code == VIP_PASSCODE)
MAX_HOURLY_PDFS = 15

def create_pdf_bytes(text):
    """Converts study guide into a clean, formatted PDF without margin cursor bugs."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    
    # Normalize special Unicode punctuation so standard Helvetica font renders cleanly
    clean = (
        text.replace("•", "-")
        .replace("’", "'")
        .replace("‘", "'")
        .replace("“", '"')
        .replace("”", '"')
        .replace("—", "-")
        .replace("–", "-")
    )
    # Strip any remaining non-latin1 characters safely
    clean = clean.encode("latin-1", "ignore").decode("latin-1")

    for line in clean.splitlines():
        line = line.strip()
        pdf.set_x(pdf.l_margin)  # Always reset cursor to left margin!
        if not line or line == "---":
            pdf.ln(4)
        elif line.startswith("### "):
            pdf.set_font("Helvetica", "B", 13)
            pdf.multi_cell(w=pdf.epw, h=8, text=line.replace("### ", "").replace("**", ""))
        elif line.startswith(("* ", "- ")):
            pdf.set_font("Helvetica", "", 11)
            pdf.multi_cell(w=pdf.epw, h=6, text="  - " + line[2:].replace("**", ""))
        else:
            pdf.set_font("Helvetica", "", 11)
            pdf.multi_cell(w=pdf.epw, h=6, text=line.replace("**", ""))
    return bytes(pdf.output())

def create_docx_bytes(text):
    """Converts study guide into a clean .docx file (opens natively in Google Docs & Word)."""
    doc = Document()
    for line in text.splitlines():
        line = line.strip()
        if not line or line == "---":
            continue
        elif line.startswith("### "):
            doc.add_heading(line.replace("### ", "").replace("**", ""), level=2)
        elif line.startswith(("* ", "- ")):
            doc.add_paragraph(line[2:].replace("**", ""), style="List Bullet")
        else:
            doc.add_paragraph(line.replace("**", ""))
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()

st.title("⚡ AP PDF Study Engine")
st.caption("Drop any digital or scanned textbook PDF (like AMSCO) to get instant key takeaways and practice questions.")

usage_badge = st.empty()

def render_usage_badge():
    if is_vip:
        usage_badge.success("👑 **VIP MODE ACTIVE** — Unlimited PDF generations unlocked")
    else:
        remaining = max(0, MAX_HOURLY_PDFS - limiter["count"])
        minutes_left = max(1, int((limiter["reset_time"] - time.time()) // 60) + 1)
        if remaining > 0:
            usage_badge.info(f"⚡ **Free Community Pool:** **{remaining} / {MAX_HOURLY_PDFS}** generations remaining this hour *(resets in ~{minutes_left} min)*")
        else:
            usage_badge.warning(f"⏳ **Hourly Limit Reached:** **0 / {MAX_HOURLY_PDFS}** generations left *(resets in ~{minutes_left} min)*")

render_usage_badge()

mode = st.selectbox(
    "Choose Study Mode:",
    [
        "5 High-Impact Key Takeaways",
        "AP Exam Practice Questions (3 MCQs + 1 SAQ)",
        "Simplified 'Explain Like I'm 15' Breakdown"
    ]
)

uploaded_file = st.file_uploader("Upload your PDF", type=["pdf"])

if uploaded_file is not None:
    if not API_KEY:
        st.error("Missing GEMINI_API_KEY! Add it to your .env file or Streamlit Secrets.")
    else:
        if not is_vip and limiter["count"] >= MAX_HOURLY_PDFS:
            minutes_left = max(1, int((limiter["reset_time"] - time.time()) // 60) + 1)
            st.warning(f"Hourly free limit reached ({MAX_HOURLY_PDFS} PDFs/hr). Resets in ~{minutes_left} min!")
            st.stop()

        if "export_fmt" not in st.session_state:
            st.session_state["export_fmt"] = "PDF"

        # Top Action Bar: Shows ONLY Generate button initially; reveals [ Download PDF | ▾ ] after generation!
        if "last_result" in st.session_state:
            col_gen, col_dl, col_arrow = st.columns([1.6, 1.5, 0.35], gap="small")
        else:
            col_gen = st.container()

        with col_gen:
            generate_clicked = st.button("⚡ Generate Study Guide", type="primary", use_container_width=True)

        if "last_result" in st.session_state:
            base_name = st.session_state["last_filename"]
            fmt = st.session_state["export_fmt"]

            if fmt == "PDF":
                file_bytes = create_pdf_bytes(st.session_state["last_result"])
                file_ext, mime_type = "pdf", "application/pdf"
            else:
                file_bytes = create_docx_bytes(st.session_state["last_result"])
                file_ext, mime_type = "docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

            with col_dl:
                st.download_button(
                    label=f"📥 Download {fmt}",
                    data=file_bytes,
                    file_name=f"{base_name}_study_guide.{file_ext}",
                    mime=mime_type,
                    type="primary",
                    use_container_width=True
                )
            with col_arrow:
                with st.popover("▾", use_container_width=True):
                    chosen = st.radio(
                        "Choose Download Format:",
                        ["PDF", "DOCX"],
                        captions=["Clean formatted PDF", "Opens in Google Docs & Word"],
                        index=0 if fmt == "PDF" else 1
                    )
                    if chosen != fmt:
                        st.session_state["export_fmt"] = chosen
                        st.rerun()

        if generate_clicked:
            with st.spinner("Reading PDF pages with Gemini AI..."):
                with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                    tmp.write(uploaded_file.read())
                    tmp_path = tmp.name

                try:
                    client = genai.Client(api_key=API_KEY)
                    with open(tmp_path, "rb") as f:
                        gemini_file = client.files.upload(
                            file=f,
                            config={"mime_type": "application/pdf"}
                        )

                    prompts = {
                        "5 High-Impact Key Takeaways": (
                            "Summarize this document into 5 clear, high-impact study bullet points. "
                            "Format every bullet with a bold topic title followed by a concise 1-2 sentence explanation."
                        ),
                        "AP Exam Practice Questions (3 MCQs + 1 SAQ)": (
                            "Based on this document, create 3 AP-style multiple-choice questions (with answers and brief explanations at the bottom) "
                            "and 1 AP-style Short Answer Question (SAQ) with a sample high-scoring response."
                        ),
                        "Simplified 'Explain Like I'm 15' Breakdown": (
                            "Break down the main ideas of this document in plain, easy-to-remember language with zero textbook jargon."
                        )
                    }

                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=[gemini_file, prompts[mode]]
                    )
                    client.files.delete(name=gemini_file.name)

                    if not is_vip:
                        limiter["count"] += 1
                    render_usage_badge()

                    st.session_state["last_result"] = response.text
                    st.session_state["last_filename"] = uploaded_file.name.replace(".pdf", "")
                    st.rerun()

                except Exception as e:
                    st.error(f"Something went wrong: {e}")
                finally:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)

        if "last_result" in st.session_state:
            st.divider()
            st.markdown(st.session_state["last_result"])
