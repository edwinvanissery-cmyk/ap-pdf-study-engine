
import os
import io
import time
import tempfile
import base64
import streamlit as st
from dotenv import load_dotenv
from google import genai
from fpdf import FPDF
from docx import Document

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
VIP_PASSCODE = os.getenv("VIP_PASSCODE")

st.set_page_config(
    page_title="AP PDF Study Engine | Vantage Studio",
    page_icon="⚡",
    layout="centered",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    :root {
        --vantage-purple: #9565f5;
        --vantage-purple-dark: #7545d6;
        --vantage-bg: #11100f;
        --vantage-card: #1b1a19;
        --vantage-border: #35312f;
        --vantage-text: #f4f1f8;
        --vantage-muted: #a39da8;
    }

    .stApp, [data-testid="stAppViewContainer"] {
        background: var(--vantage-bg);
        color: var(--vantage-text);
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    .block-container {
        max-width: 850px;
        padding-top: 2.5rem;
        padding-bottom: 3rem;
    }

    h1, h2, h3, p, label {
        color: var(--vantage-text);
    }

    .brand-header {
        display: flex;
        align-items: center;
        gap: 11px;
        margin-bottom: 35px;
    }

    .brand-header img {
        width: 38px;
        height: 38px;
        object-fit: contain;
    }

    .brand-name {
        font-size: 17px;
        font-weight: 800;
        letter-spacing: -0.4px;
        color: #f4f1f8;
    }

    .app-heading {
        font-size: 2.15rem;
        font-weight: 800;
        letter-spacing: -1.2px;
        margin-bottom: 7px;
        color: #f4f1f8;
    }

    .app-description {
        color: var(--vantage-muted);
        font-size: 0.92rem;
        line-height: 1.6;
        margin-bottom: 23px;
    }

    .stButton > button,
    .stDownloadButton > button {
        background: var(--vantage-purple-dark);
        color: white;
        border: 1px solid var(--vantage-purple-dark);
        border-radius: 9px;
        font-weight: 650;
        transition: 0.2s ease;
    }

    .stButton > button:hover,
    .stDownloadButton > button:hover {
        background: var(--vantage-purple);
        border-color: var(--vantage-purple);
        color: white;
    }

    .stButton > button:focus,
    .stDownloadButton > button:focus {
        box-shadow: 0 0 0 2px rgba(149, 101, 245, 0.35);
        border-color: var(--vantage-purple);
        color: white;
    }

    @keyframes upgradeGlow {
        0%, 100% {
            box-shadow: 0 0 5px rgba(149, 101, 245, 0.25),
                        0 0 12px rgba(149, 101, 245, 0.12);
        }
        50% {
            box-shadow: 0 0 12px rgba(149, 101, 245, 0.55),
                        0 0 25px rgba(149, 101, 245, 0.25);
        }
    }

    div.st-key-upgrade_entry button {
        background: linear-gradient(100deg, #7545d6, #9565f5);
        border: 1px solid #a982ff;
        color: white;
        font-weight: 750;
        animation: upgradeGlow 2.5s ease-in-out infinite;
        transition: 0.2s ease;
    }

    div.st-key-upgrade_entry button:hover {
        background: linear-gradient(100deg, #9565f5, #aa83ff);
        border-color: #c0a5ff;
        transform: translateY(-2px);
        box-shadow: 0 0 18px rgba(149, 101, 245, 0.65);
    }

    .upgrade-card {
        background: #1b1a19;
        border: 1px solid #35312f;
        border-radius: 14px;
        padding: 22px;
        height: 100%;
    }

    .upgrade-card.pro {
        border-color: #9565f5;
        background: linear-gradient(145deg, #211b30, #1b1a19);
    }

    .upgrade-price {
        font-size: 2rem;
        font-weight: 800;
        color: #f4f1f8;
        margin: 8px 0 15px;
    }

    .upgrade-muted {
        color: #a39da8;
        font-size: 0.88rem;
        line-height: 1.6;
    }

    [data-testid="stFileUploader"] {
        background: var(--vantage-card);
        border: 1px solid #3a343e;
        border-radius: 13px;
        padding: 12px;
    }

    [data-testid="stFileUploaderDropzone"] {
        background: #211f20;
        border: 1px dashed #51445e;
        border-radius: 10px;
    }

    [data-testid="stFileUploaderDropzone"]:hover {
        border-color: var(--vantage-purple);
    }

    [data-testid="stMetric"] {
        background: var(--vantage-card);
        border: 1px solid var(--vantage-border);
        border-radius: 12px;
        padding: 15px 17px;
    }

    [data-testid="stMetricLabel"] {
        color: #aaa1b2;
    }

    [data-testid="stMetricValue"] {
        color: var(--vantage-text);
    }

    [data-testid="stTextArea"] textarea,
    [data-testid="stTextInput"] input {
        background: #211f20;
        color: white;
        border: 1px solid var(--vantage-border);
        border-radius: 8px;
    }

    [data-testid="stAlert"] {
        border-radius: 10px;
    }

    [data-testid="stProgressBar"] > div > div {
        background-color: var(--vantage-purple);
    }

    [data-testid="stSidebar"] {
        background: #171514;
    }

    hr {
        border-color: var(--vantage-border);
    }

    @media (max-width: 650px) {
        .block-container {
            padding-top: 1.5rem;
        }

        .app-heading {
            font-size: 1.75rem;
        }

        .brand-header {
            margin-bottom: 27px;
        }
    }
</style>
""", unsafe_allow_html=True)

logo_path = "vantage-studio-v-logo.png"

if os.path.exists(logo_path):
    with open(logo_path, "rb") as logo_file:
        logo_data = base64.b64encode(logo_file.read()).decode()

    st.markdown(f"""
    <div class="brand-header">
        <img src="data:image/png;base64,{logo_data}">
        <span class="brand-name">VANTAGE STUDIO</span>
    </div>
    """, unsafe_allow_html=True)
else:
    st.markdown("""
    <div class="brand-header">
        <span style="font-size:30px;font-weight:900;color:#9565f5;">V</span>
        <span class="brand-name">VANTAGE STUDIO</span>
    </div>
    """, unsafe_allow_html=True)


if st.query_params.get("page") == "upgrade":
    st.markdown("""
    <div style="text-align:center; margin-top:15px;">
        <div style="color:#9565f5;font-weight:750;letter-spacing:1px;">
            VANTAGE STUDIO
        </div>
        <h1 style="font-size:2.2rem;margin-bottom:5px;">
            AP Study Engine Pro
        </h1>
        <p style="color:#a39da8;">
            More powerful tools for your studying.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    free_col, pro_col = st.columns(2, gap="medium")

    with free_col:
        st.markdown("""
        <div class="upgrade-card">
            <h3>Free</h3>
            <div class="upgrade-price">
                $0 <span style="font-size:14px;font-weight:400;">/ month</span>
            </div>
            <p class="upgrade-muted">
                Everything currently available in AP Study Engine.
            </p>
            <hr>
            <p>✓ 5 high-impact key takeaways</p>
            <p>✓ 3 MCQs + 1 SAQ</p>
            <p>✓ Simplified explanations</p>
            <p>✓ PDF and DOCX exports</p>
            <p>✓ Shared hourly generation limit</p>
        </div>
        """, unsafe_allow_html=True)

    with pro_col:
        st.markdown("""
        <div class="upgrade-card pro">
            <div style="color:#b99aff;font-weight:750;font-size:12px;">
                VANTAGE PRO
            </div>
            <h3>Pro</h3>
            <div class="upgrade-price">
                $3.99 <span style="font-size:14px;font-weight:400;">/ month</span>
            </div>
            <p class="upgrade-muted">
                Planned additional study capabilities.
            </p>
            <hr>
            <p>✦ Expanded practice question sets</p>
            <p>✦ Interactive answer checking</p>
            <p>✦ More detailed explanations</p>
            <p>✦ Additional study tools</p>
            <p>✦ Expanded usage limits</p>
            <div style="margin-top:15px;color:#b99aff;font-size:12px;">
                Planned features — not available yet.
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    st.info(
        "Pro subscriptions are not available yet. "
        "We're preparing the payment system and additional features."
    )

    if st.button("← Back to AP Study Engine", use_container_width=True):
        st.query_params.clear()
        st.rerun()

    st.stop()


upgrade_col, = st.columns([1])

with upgrade_col:
    if st.button(
        "✦  Explore AP Study Engine Pro",
        key="upgrade_entry",
        use_container_width=True
    ):
        st.query_params["page"] = "upgrade"
        st.rerun()


@st.cache_resource
def get_global_limiter():
    return {"count": 0, "reset_time": time.time() + 3600}


limiter = get_global_limiter()

if time.time() > limiter["reset_time"]:
    limiter["count"] = 0
    limiter["reset_time"] = time.time() + 3600

with st.sidebar.expander("Admin Access"):
    vip_code = st.text_input("Passcode", type="password")

is_vip = bool(VIP_PASSCODE and vip_code == VIP_PASSCODE)
MAX_HOURLY_PDFS = 15


def create_pdf_bytes(text, doc_title="AP Study Guide", study_mode="Key Takeaways"):
    pdf = FPDF()
    pdf.set_margins(18, 18, 18)
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=18)

    pdf.set_fill_color(35, 25, 55)
    pdf.rect(0, 0, 210, 34, style="F")
    pdf.set_xy(18, 9)
    pdf.set_text_color(185, 150, 255)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(0, 5, study_mode.upper(), new_x="LMARGIN", new_y="NEXT")

    pdf.set_x(18)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 15)
    clean_title = doc_title.encode("latin-1", "ignore").decode("latin-1")[:55]
    pdf.cell(0, 9, clean_title, new_x="LMARGIN", new_y="NEXT")

    pdf.set_y(42)

    clean = (
        text.replace("•", "-")
        .replace("’", "'").replace("‘", "'")
        .replace("“", '"').replace("”", '"')
        .replace("—", "-").replace("–", "-")
    ).encode("latin-1", "ignore").decode("latin-1")

    for line in clean.splitlines():
        line = line.strip()
        pdf.set_x(pdf.l_margin)

        if not line or line == "---":
            pdf.ln(3)

        elif line.startswith("### "):
            pdf.ln(3)
            pdf.set_text_color(105, 65, 170)
            pdf.set_font("Helvetica", "B", 13)
            pdf.multi_cell(
                w=pdf.epw,
                h=7,
                text=line.replace("### ", "").replace("**", "")
            )
            pdf.set_draw_color(210, 216, 232)
            pdf.line(
                pdf.l_margin,
                pdf.get_y() + 1,
                210 - pdf.r_margin,
                pdf.get_y() + 1
            )
            pdf.ln(3)

        elif line.startswith(("* ", "- ")):
            item = line[2:].replace("**", "")
            pdf.set_text_color(35, 42, 60)
            pdf.set_font("Helvetica", "", 11)

            if ":" in item and len(item.split(":")[0]) < 65:
                lead, rest = item.split(":", 1)
                pdf.multi_cell(
                    w=pdf.epw,
                    h=6.5,
                    text=f"**- {lead}:**{rest}",
                    markdown=True
                )
            else:
                pdf.multi_cell(w=pdf.epw, h=6.5, text=f"- {item}")

            pdf.ln(2.5)

        else:
            pdf.set_text_color(45, 50, 62)
            pdf.set_font("Helvetica", "", 11)
            pdf.multi_cell(
                w=pdf.epw,
                h=6.5,
                text=line.replace("**", "")
            )
            pdf.ln(2)

    return bytes(pdf.output())


def create_docx_bytes(text, doc_title="AP Study Guide", study_mode="Key Takeaways"):
    doc = Document()
    doc.add_heading(doc_title, level=1)

    subtitle = doc.add_paragraph(study_mode.upper())
    subtitle.runs[0].bold = True

    for line in text.splitlines():
        line = line.strip()

        if not line or line == "---":
            continue

        elif line.startswith("### "):
            doc.add_heading(
                line.replace("### ", "").replace("**", ""),
                level=2
            )

        elif line.startswith(("* ", "- ")):
            item = line[2:].replace("**", "")
            p = doc.add_paragraph(style="List Bullet")

            if ":" in item and len(item.split(":")[0]) < 65:
                lead, rest = item.split(":", 1)
                run_lead = p.add_run(f"{lead}:")
                run_lead.bold = True
                p.add_run(rest)
            else:
                p.add_run(item)

        else:
            doc.add_paragraph(line.replace("**", ""))

    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


st.markdown("""
<div class="app-heading">📚 AP PDF Study Engine</div>
<div class="app-description">
Drop any digital or scanned textbook PDF to get instant key takeaways and practice questions.
</div>
""", unsafe_allow_html=True)

usage_badge = st.empty()


def render_usage_badge():
    if is_vip:
        usage_badge.success("👑 **VIP MODE ACTIVE** — Unlimited PDF generations unlocked")
    else:
        remaining = max(0, MAX_HOURLY_PDFS - limiter["count"])
        minutes_left = max(1, int((limiter["reset_time"] - time.time()) // 60) + 1)

        if remaining > 0:
            usage_badge.info(
                f"⚡ **Free Community Pool:** "
                f"**{remaining} / {MAX_HOURLY_PDFS}** generations remaining this hour "
                f"*(resets in ~{minutes_left} min)*"
            )
        else:
            usage_badge.warning(
                f"⏳ **Hourly Limit Reached:** "
                f"**0 / {MAX_HOURLY_PDFS}** generations left "
                f"*(resets in ~{minutes_left} min)*"
            )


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
            st.warning(
                f"Hourly free limit reached ({MAX_HOURLY_PDFS} PDFs/hr). "
                f"Resets in ~{minutes_left} min!"
            )
            st.stop()

        if "export_fmt" not in st.session_state:
            st.session_state["export_fmt"] = "PDF"

        if "last_result" in st.session_state:
            col_gen, col_dl, col_arrow = st.columns([1.6, 1.5, 0.35], gap="small")
        else:
            col_gen = st.container()

        with col_gen:
            generate_clicked = st.button(
                "⚡ Generate Study Guide",
                type="primary",
                use_container_width=True
            )

        if "last_result" in st.session_state:
            base_name = st.session_state["last_filename"]
            fmt = st.session_state["export_fmt"]

            if fmt == "PDF":
                file_bytes = create_pdf_bytes(
                    st.session_state["last_result"],
                    base_name,
                    mode
                )
                file_ext = "pdf"
                mime_type = "application/pdf"

            else:
                file_bytes = create_docx_bytes(
                    st.session_state["last_result"],
                    base_name,
                    mode
                )
                file_ext = "docx"
                mime_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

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
                        captions=[
                            "Clean formatted PDF",
                            "Opens in Google Docs & Word"
                        ],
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

