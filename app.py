import os
import time
import tempfile
import streamlit as st
from dotenv import load_dotenv
from google import genai

# Load your private API key from .env (or Streamlit Secrets when deployed)
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

st.set_page_config(page_title="AP PDF Study Engine", page_icon="⚡", layout="centered")

# Global server-side limiter (survives page refreshes across all visitors)
@st.cache_resource
def get_global_limiter():
    return {"count": 0, "reset_time": time.time() + 3600}

limiter = get_global_limiter()
if time.time() > limiter["reset_time"]:
    limiter["count"] = 0
    limiter["reset_time"] = time.time() + 3600

# Secret VIP bypass in the sidebar so you never lock yourself out
vip_code = st.sidebar.text_input("VIP Passcode (Optional)", type="password")
is_vip = (vip_code == "vantage15")  # Change this password if you want
MAX_HOURLY_PDFS = 15

st.title("⚡ AP PDF Study Engine")
st.caption("Drop any digital or scanned textbook PDF (like AMSCO) to get instant key takeaways and practice questions.")

# Mode selector so students get more than a basic summary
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
            minutes_left = int((limiter["reset_time"] - time.time()) // 60) + 1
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

                    st.success("Done!")
                    if not is_vip:
                        limiter["count"] += 1
                    st.markdown(response.text)
                except Exception as e:
                    st.error(f"Something went wrong: {e}")
                finally:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
