import os
import time
import tempfile
import streamlit as st
from dotenv import load_dotenv
from google import genai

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

# Secret VIP bypass in the sidebar (password is hidden in Streamlit Secrets, NOT in GitHub code!)
with st.sidebar.expander("Admin Access"):
    vip_code = st.text_input("Passcode", type="password")
is_vip = bool(VIP_PASSCODE and vip_code == VIP_PASSCODE)
MAX_HOURLY_PDFS = 15

st.title("⚡ AP PDF Study Engine")
st.caption("Drop any digital or scanned textbook PDF (like AMSCO) to get instant key takeaways and practice questions.")

# Prominent, high-visibility usage banner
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

# Mode selector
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

        if st.button("Generate Study Guide", type="primary"):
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

                    # Save result in session_state so it stays visible even after clicking Download!
                    st.session_state["last_result"] = response.text
                    st.session_state["last_filename"] = uploaded_file.name.replace(".pdf", "")

                except Exception as e:
                    st.error(f"Something went wrong: {e}")
                finally:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)

        # Display the study guide AND the download button right below it
        if "last_result" in st.session_state:
            st.success("Study Guide Ready!")
            st.markdown(st.session_state["last_result"])
            st.download_button(
                label="📥 Download Study Guide (.txt)",
                data=st.session_state["last_result"].replace("**", ""),
                file_name=f"{st.session_state['last_filename']}_study_guide.txt",
                mime="text/plain"
            )

