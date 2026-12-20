import os
import tempfile
import streamlit as st
from dotenv import load_dotenv
from google import genai

# Load your private API key from .env (or Streamlit Secrets when deployed)
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

st.set_page_config(page_title="AP PDF Study Engine", page_icon="⚡", layout="centered")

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
        st.error("Missing GEMINI_API_KEY! Add it to your .env file.")
    else:
        if "uses" not in st.session_state:
            st.session_state.uses = 0
        if st.session_state.uses >= 3:
            st.warning("Free preview limit reached (3 PDFs per session). Refresh or check back later!")
            st.stop()

        if st.button("Generate Study Guide", type="primary"):
            with st.spinner("Reading PDF pages with Gemini AI..."):
                # Save uploaded browser file temporarily so Gemini can read it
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
                    st.session_state.uses += 1
                    st.markdown(response.text)
                except Exception as e:
                    st.error(f"Something went wrong: {e}")
                finally:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
