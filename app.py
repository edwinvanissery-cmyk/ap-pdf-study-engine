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
    """Converts markdown-ish study guide into a clean, readable PDF."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    
    # Replace smart quotes/bullets so standard PDF fonts never crash on special characters
    clean = text.replace("•", "-").replace("’", "'").replace("“", '"').replace("”", '"').replace("—", "-")
    
    for line in clean.splitlines():
        line = line.strip()
        if not line or line == "---":
            pdf.ln(3)
        elif line.startswith("### "):
            pdf.set_font("Helvetica", "B", 13)
            pdf.multi_cell(0, 8, line.replace("### ", "").replace("**", ""))
        elif line.startswith(("* ", "- ")):
            pdf.set_font("Helvetica", "", 11)
            pdf.multi_cell(0, 6, "  - " + line[2:].replace("**", ""))
        else:
            pdf.set_font("Helvetica", "", 11)
            pdf.multi_cell(0, 6, line.replace("**", ""))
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

        # Top Action Bar: Generate button + Format Dropdown + Bold Download button side-by-side!
        col1, col2, col3 = st.columns([1.4, 1.3, 1.5])
        with col1:
            generate_clicked = st.button("⚡ Generate Guide", type="primary", use_container_width=True)
        with col2:
            export_format = st.selectbox("Export As", ["PDF (.pdf)", "Google Doc / Word (.docx)"], label_visibility="collapsed")
        with col3:
            if "last_result" in st.session_state:
                base_name = st.session_state["last_filename"]
                if export_format == "PDF (.pdf)":
                    file_bytes = create_pdf_bytes(st.session_state["last_result"])
                    file_ext, mime_type = "pdf", "application/pdf"
                else:
                    file_bytes = create_docx_bytes(st.session_state["last_result"])
                    file_ext, mime_type = "docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

                st.download_button(
                    label=f"📥 Download {file_ext.upper()}",
                    data=file_bytes,
                    file_name=f"{base_name}_study_guide.{file_ext}",
                    mime=mime_type,
                    type="primary",
                    use_container_width=True
                )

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
                    st.rerun()  # Refreshes top row immediately so the bold Download button appears right next to Generate!

                except Exception as e:
                    st.error(f"Something went wrong: {e}")
                finally:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)

        if "last_result" in st.session_state:
            st.divider()
            st.markdown(st.session_state["last_result"])
