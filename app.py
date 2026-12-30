import os
import io
import time
import tempfile
import base64
from datetime import datetime, timezone

import pandas as pd
import streamlit as st
import stripe

from dotenv import load_dotenv
from google import genai
from fpdf import FPDF
from docx import Document
from supabase import create_client

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY")
VIP_PASSCODE = os.getenv("VIP_PASSCODE") or st.secrets.get("VIP_PASSCODE")

SUPABASE_URL = st.secrets.get("SUPABASE_URL")
SUPABASE_SECRET_KEY = st.secrets.get("SUPABASE_SECRET_KEY")

STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY") or st.secrets.get("STRIPE_SECRET_KEY")
STRIPE_PRICE_ID = "price_1Us9loCS5OZJaAiAMvjrQ1iy"

APP_URL = "https://ap-study-engine.streamlit.app/"
APP_ID = "ap"

FREE_DAILY_LIMIT = 2
PRO_DAILY_LIMIT = 30
MAX_PDF_SIZE_MB = 20

stripe.api_key = STRIPE_SECRET_KEY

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

    [data-testid="stHeader"] { background: transparent; }

    .block-container {
        max-width: 850px;
        padding-top: 2.5rem;
        padding-bottom: 3rem;
    }

    h1, h2, h3, p, label { color: var(--vantage-text); }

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

    .stButton > button, .stDownloadButton > button,
    .stLinkButton > a {
        background: var(--vantage-purple-dark);
        color: white;
        border: 1px solid var(--vantage-purple-dark);
        border-radius: 9px;
        font-weight: 650;
        transition: 0.2s ease;
    }

    .stButton > button:hover, .stDownloadButton > button:hover,
    .stLinkButton > a:hover {
        background: var(--vantage-purple);
        border-color: var(--vantage-purple);
        color: white;
    }

    [data-testid="stLinkButton"] a,
    [data-testid="stLinkButton"] a *,
    [data-testid="stLinkButton"] a p,
    [data-testid="stLinkButton"] a span {
        color: #ffffff !important;
        opacity: 1 !important;
        filter: none !important;
        font-weight: 700 !important;
    }

    [data-testid="stLinkButton"] a {
        background: #7545d6 !important;
        border-color: #7545d6 !important;
    }

    [data-testid="stLinkButton"] a:hover {
        background: #9565f5 !important;
        border-color: #9565f5 !important;
    }

    .stButton > button:focus, .stDownloadButton > button:focus {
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

    @keyframes loginGlow {
        0%, 100% {
            box-shadow: 0 0 0 1px rgba(149,101,245,.22),
                        0 0 18px rgba(149,101,245,.12);
            border-color: rgba(149,101,245,.55);
        }
        50% {
            box-shadow: 0 0 0 1px rgba(149,101,245,.42),
                        0 0 28px rgba(149,101,245,.24);
            border-color: rgba(185,154,255,.9);
        }
    }

    .st-key-vantage-login-card [data-testid="stVerticalBlockBorderWrapper"] {
        border: 1px solid rgba(149,101,245,.65);
        border-radius: 16px;
        background: linear-gradient(145deg, rgba(149,101,245,.12), rgba(27,26,25,.98) 58%);
        animation: loginGlow 3.4s ease-in-out infinite;
    }

    .vantage-login-kicker {
        color: #b99aff;
        font-size: .72rem;
        font-weight: 800;
        letter-spacing: 1.3px;
        text-transform: uppercase;
        margin-bottom: .25rem;
    }

    .st-key-vantage-login-card .stButton > button {
        background: linear-gradient(100deg, #7545d6, #9565f5);
        border: 1px solid #b99aff;
        box-shadow: 0 0 15px rgba(149,101,245,.28);
        font-weight: 800;
        min-height: 2.8rem;
    }

    .st-key-vantage-login-card .stButton > button:hover {
        background: linear-gradient(100deg, #9565f5, #aa83ff);
        box-shadow: 0 0 22px rgba(149,101,245,.55);
        transform: translateY(-1px);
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

    [data-testid="stMetricLabel"] { color: #aaa1b2; }
    [data-testid="stMetricValue"] { color: var(--vantage-text); }

    [data-testid="stTextArea"] textarea,
    [data-testid="stTextInput"] input {
        background: #211f20;
        color: white;
        border: 1px solid var(--vantage-border);
        border-radius: 8px;
    }

    [data-testid="stAlert"] { border-radius: 10px; }

    .st-key-ap-pro-status-card {
        height: auto !important;
        min-height: 0 !important;
        overflow: visible !important;
    }

    .st-key-ap-pro-status-card [data-testid="stVerticalBlockBorderWrapper"] {
        height: auto !important;
        min-height: 0 !important;
        overflow: visible !important;
        background: linear-gradient(135deg, rgba(149, 101, 245, 0.14), rgba(33, 27, 48, 0.96) 58%, #1b1a19);
        border: 1px solid rgba(149, 101, 245, 0.58);
        border-radius: 16px;
        padding: 20px 22px !important;
    }

    .st-key-ap-pro-status-card [data-testid="stLinkButton"] {
        display: flex;
        justify-content: flex-end;
        width: 100%;
    }

    .st-key-ap-pro-status-card [data-testid="stLinkButton"] a,
    .st-key-ap-pro-status-card [data-testid="stLinkButton"] a * {
        background: #17151d !important;
        color: #c9c3d0 !important;
        border: 1px solid rgba(210, 202, 224, 0.18) !important;
        border-radius: 999px !important;
        box-shadow: none !important;
        font-size: 0.82rem !important;
        font-weight: 600 !important;
        line-height: 1.2 !important;
        padding: 0.38rem 0.82rem !important;
        min-height: 0 !important;
        height: auto !important;
        white-space: nowrap !important;
        text-decoration: none !important;
    }

    .st-key-ap-pro-status-card [data-testid="stLinkButton"] a:hover,
    .st-key-ap-pro-status-card [data-testid="stLinkButton"] a:hover * {
        background: #211d2a !important;
        color: #f4f1f8 !important;
        border-color: rgba(149, 101, 245, 0.45) !important;
    }

    [data-testid="stProgressBar"] > div > div {
        background-color: var(--vantage-purple);
    }

    [data-testid="stSidebar"] { background: #171514; }

    hr { border-color: var(--vantage-border); }

    @media (max-width: 650px) {
        .block-container { padding-top: 1.5rem; }
        .app-heading { font-size: 1.75rem; }
        .brand-header { margin-bottom: 27px; }
    }

    @media (prefers-reduced-motion: reduce) {
        .st-key-vantage-login-card [data-testid="stVerticalBlockBorderWrapper"],
        div.st-key-upgrade_entry button {
            animation: none;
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


@st.cache_resource
def get_supabase_client():
    if not SUPABASE_URL or not SUPABASE_SECRET_KEY:
        return None
    return create_client(SUPABASE_URL, SUPABASE_SECRET_KEY)


supabase = get_supabase_client()


def get_google_user_id():
    if not st.user.is_logged_in:
        return None

    try:
        claims = st.user
        expires_at = claims.get("exp")

        if expires_at and int(expires_at) <= int(time.time()):
            st.logout()
            return None

        if claims.get("email_verified") is not True:
            return None

        return claims.get("sub")

    except Exception:
        return None


google_user_id = get_google_user_id()
user_email = st.user.get("email", "") if google_user_id else ""
is_authenticated = bool(google_user_id)


def get_daily_usage(user_id):
    response = supabase.rpc(
        "get_google_daily_usage",
        {"p_user_id": user_id, "p_app_id": APP_ID}
    ).execute()

    data = response.data

    if isinstance(data, list):
        data = data[0] if data else None

    if not data:
        return {"used": 0, "daily_limit": FREE_DAILY_LIMIT}

    return {
        "used": int(data.get("used", 0)),
        "daily_limit": int(data.get("daily_limit", FREE_DAILY_LIMIT))
    }


def consume_daily_usage(user_id):
    response = supabase.rpc(
        "consume_google_daily_usage",
        {"p_user_id": user_id, "p_app_id": APP_ID}
    ).execute()

    data = response.data

    if isinstance(data, list):
        data = data[0] if data else None

    if not data:
        raise RuntimeError("Supabase returned an empty usage response.")

    return {
        "allowed": bool(data.get("allowed")),
        "used": int(data.get("used", 0)),
        "daily_limit": int(data.get("daily_limit", FREE_DAILY_LIMIT))
    }


def stripe_object_to_dict(value):
    if isinstance(value, dict):
        return value

    if hasattr(value, "to_dict"):
        converted = value.to_dict()
        if isinstance(converted, dict):
            return converted

    if hasattr(value, "to_dict_recursive"):
        converted = value.to_dict_recursive()
        if isinstance(converted, dict):
            return converted

    if hasattr(value, "__dict__"):
        return dict(vars(value))

    return {}


def stripe_period_end(subscription):
    subscription = stripe_object_to_dict(subscription)
    timestamps = []

    legacy_end = subscription.get("current_period_end")
    if legacy_end:
        timestamps.append(int(legacy_end))

    items = stripe_object_to_dict(subscription.get("items") or {})
    for item_value in items.get("data") or []:
        item = stripe_object_to_dict(item_value)
        item_end = item.get("current_period_end")
        if item_end:
            timestamps.append(int(item_end))

    if not timestamps:
        return None

    return datetime.fromtimestamp(
        max(timestamps),
        tz=timezone.utc
    ).isoformat()


def get_pro_entitlement(user_id):
    response = (
        supabase.table("google_app_entitlements")
        .select("*")
        .eq("user_id", user_id)
        .eq("app_id", APP_ID)
        .limit(1)
        .execute()
    )

    rows = response.data or []
    if not rows:
        return None

    entitlement = rows[0]
    status = (entitlement.get("subscription_status") or "").lower()

    if status not in ("active", "trialing"):
        return None

    period_end = entitlement.get("current_period_end")
    if period_end:
        try:
            end_date = datetime.fromisoformat(
                period_end.replace("Z", "+00:00")
            )
            if end_date <= datetime.now(timezone.utc):
                return None
        except (ValueError, TypeError, AttributeError):
            return None

    return entitlement


def sync_checkout_session(session_id, signed_in_user_id):
    if not STRIPE_SECRET_KEY:
        raise RuntimeError("Stripe is not configured in Streamlit Secrets.")

    stripe.api_key = STRIPE_SECRET_KEY
    session_object = stripe.checkout.Session.retrieve(
        session_id,
        expand=["subscription", "line_items"]
    )
    session = stripe_object_to_dict(session_object)

    session_metadata = session.get("metadata") or {}
    if session.get("mode") != "subscription":
        raise ValueError("This Checkout Session is not a subscription.")
    if session.get("status") != "complete":
        raise ValueError("Stripe has not marked this Checkout Session complete.")
    if session.get("client_reference_id") != signed_in_user_id:
        raise PermissionError("This purchase belongs to a different Google account.")
    if session_metadata.get("user_id") != signed_in_user_id:
        raise PermissionError("This Checkout Session is not linked to your Google account.")
    if session_metadata.get("app_id") != APP_ID:
        raise ValueError("This Checkout Session belongs to a different Vantage app.")
    if session_metadata.get("price_id") != STRIPE_PRICE_ID:
        raise ValueError("The Checkout Session price does not match AP Study Engine Pro.")

    subscription_value = session.get("subscription")
    if not subscription_value:
        raise ValueError("Stripe did not attach a subscription to this Checkout Session.")

    if isinstance(subscription_value, dict):
        subscription_id = subscription_value.get("id")
    else:
        subscription_id = str(subscription_value)

    if not subscription_id:
        raise ValueError("Stripe did not return a subscription ID.")

    subscription_object = stripe.Subscription.retrieve(
        subscription_id,
        expand=["items.data.price"]
    )
    subscription = stripe_object_to_dict(subscription_object)
    subscription_metadata = subscription.get("metadata") or {}

    if subscription_metadata.get("user_id") != signed_in_user_id:
        raise PermissionError("The Stripe subscription is not linked to this Google account.")
    if subscription_metadata.get("app_id") != APP_ID:
        raise ValueError("The Stripe subscription belongs to a different Vantage app.")
    if subscription_metadata.get("price_id") != STRIPE_PRICE_ID:
        raise ValueError("The Stripe subscription metadata has the wrong Pro price.")

    price_ids = []
    subscription_items = stripe_object_to_dict(
        subscription.get("items") or {}
    ).get("data") or []

    for item_value in subscription_items:
        item = stripe_object_to_dict(item_value)
        price = item.get("price") or {}
        if isinstance(price, str):
            price_id = price
        else:
            price_id = stripe_object_to_dict(price).get("id")
        if price_id:
            price_ids.append(price_id)

    if STRIPE_PRICE_ID not in price_ids:
        raise ValueError("The subscription price does not match AP Study Engine Pro.")

    subscription_status = (subscription.get("status") or "").lower()
    if subscription_status not in ("active", "trialing"):
        raise ValueError(
            f"Stripe subscription status is {subscription_status!r}, not active."
        )

    customer_value = subscription.get("customer")
    if isinstance(customer_value, dict):
        customer_id = customer_value.get("id")
    else:
        customer_id = customer_value

    entitlement = {
        "user_id": signed_in_user_id,
        "app_id": APP_ID,
        "stripe_customer_id": customer_id,
        "stripe_subscription_id": subscription_id,
        "stripe_price_id": STRIPE_PRICE_ID,
        "subscription_status": subscription_status,
        "current_period_end": stripe_period_end(subscription),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }

    result = supabase.table("google_app_entitlements").upsert(
        entitlement,
        on_conflict="user_id,app_id"
    ).execute()

    if not result.data and not get_pro_entitlement(signed_in_user_id):
        raise RuntimeError("Supabase did not confirm the saved AP Study Engine Pro entitlement.")

    return True


def create_checkout_session(user_id, email):
    if not STRIPE_SECRET_KEY:
        raise RuntimeError("Stripe is not configured in Streamlit Secrets.")

    stripe.api_key = STRIPE_SECRET_KEY

    checkout_parameters = {
        "mode": "subscription",
        "allow_promotion_codes": True,
        "line_items": [
            {
                "price": STRIPE_PRICE_ID,
                "quantity": 1
            }
        ],
        "client_reference_id": user_id,
        "metadata": {
            "user_id": user_id,
            "app_id": APP_ID,
            "price_id": STRIPE_PRICE_ID
        },
        "subscription_data": {
            "metadata": {
                "user_id": user_id,
                "app_id": APP_ID,
                "price_id": STRIPE_PRICE_ID
            }
        },
        "success_url": (
            APP_URL
            + "?payment=success&session_id={CHECKOUT_SESSION_ID}"
        ),
        "cancel_url": APP_URL + "?page=upgrade&payment=cancelled"
    }

    if email:
        checkout_parameters["customer_email"] = email

    session = stripe.checkout.Session.create(**checkout_parameters)

    checkout_url = getattr(session, "url", None)
    if not checkout_url:
        session_data = stripe_object_to_dict(session)
        checkout_url = session_data.get("url")

    if not checkout_url:
        raise RuntimeError("Stripe did not return a Checkout URL.")

    return checkout_url


def get_checkout_url_for_user(user_id, email):
    checkout_url = st.session_state.get("ap_checkout_url")
    checkout_user = st.session_state.get("ap_checkout_user")
    checkout_created_at = st.session_state.get("ap_checkout_created_at", 0)

    expired = (
        not checkout_created_at
        or time.time() - checkout_created_at >= 23 * 60 * 60
    )

    if checkout_user != user_id or expired:
        st.session_state.pop("ap_checkout_url", None)
        st.session_state.pop("ap_checkout_user", None)
        st.session_state.pop("ap_checkout_created_at", None)
        checkout_url = None

    if not checkout_url:
        checkout_url = create_checkout_session(user_id, email)
        st.session_state["ap_checkout_url"] = checkout_url
        st.session_state["ap_checkout_user"] = user_id
        st.session_state["ap_checkout_created_at"] = time.time()

    return checkout_url


def create_customer_portal_url(customer_id):
    if not STRIPE_SECRET_KEY:
        raise RuntimeError("Stripe is not configured in Streamlit Secrets.")

    stripe.api_key = STRIPE_SECRET_KEY
    portal_session = stripe.billing_portal.Session.create(
        customer=customer_id,
        return_url=APP_URL
    )

    portal_url = getattr(portal_session, "url", None)
    if not portal_url:
        portal_url = stripe_object_to_dict(portal_session).get("url")

    if not portal_url:
        raise RuntimeError("Stripe did not return a subscription management URL.")

    return portal_url


def is_retryable_gemini_error(error):
    message = str(error).lower()

    return any(
        marker in message
        for marker in (
            "429",
            "resource_exhausted",
            "rate limit",
            "503",
            "service unavailable",
            "504",
            "deadline exceeded"
        )
    )


def generate_with_retry(client, gemini_file, prompt):
    last_error = None

    for attempt in range(3):
        try:
            return client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=[gemini_file, prompt]
            )

        except Exception as error:
            last_error = error

            if not is_retryable_gemini_error(error) or attempt == 2:
                raise

            time.sleep(2 ** (attempt + 1))

    raise last_error


if not supabase:
    st.error(
        "Supabase is not configured. Add SUPABASE_URL and "
        "SUPABASE_SECRET_KEY to Streamlit Secrets."
    )
    st.stop()


if not STRIPE_SECRET_KEY:
    st.warning("Stripe is not configured. Pro checkout is temporarily unavailable.")


is_vip = bool(
    VIP_PASSCODE
    and st.session_state.get("vip_passcode", "") == VIP_PASSCODE
)

pro_entitlement = None
is_pro = False

if is_authenticated:
    try:
        pro_entitlement = get_pro_entitlement(google_user_id)
        is_pro = bool(pro_entitlement)
    except Exception as error:
        st.error(f"Couldn't verify your subscription: {error}")
        st.stop()

payment_status = (
    st.query_params.get("payment")
    or st.query_params.get("payment_status")
)
checkout_session_id = st.query_params.get("session_id")
payment_sync_error = None

if payment_status == "success":
    st.session_state.pop("ap_checkout_url", None)
    st.session_state.pop("ap_checkout_user", None)
    st.session_state.pop("ap_checkout_created_at", None)

    if is_authenticated and checkout_session_id:
        already_synced = (
            st.session_state.get("ap_checkout_synced_session")
            == checkout_session_id
        )

        if not already_synced:
            try:
                sync_checkout_session(checkout_session_id, google_user_id)
                st.session_state["ap_checkout_synced_session"] = checkout_session_id
                st.query_params.pop("session_id", None)
            except Exception as error:
                payment_sync_error = (
                    f"{type(error).__name__}: {str(error)[:240]}"
                )

        try:
            pro_entitlement = get_pro_entitlement(google_user_id)
            is_pro = bool(pro_entitlement)
        except Exception as error:
            payment_sync_error = payment_sync_error or str(error)

    if not is_pro and not is_authenticated:
        st.info(
            "Checkout returned successfully. Sign in with the same Google "
            "account used during checkout so we can verify your subscription."
        )
    elif payment_sync_error:
        st.error(
            "Stripe checkout returned, but Pro could not be verified: "
            + payment_sync_error
        )
        st.caption(
            "Do not purchase again. Check the subscription and Stripe webhook "
            "delivery before trying checkout again."
        )
    else:
        st.warning(
            "Stripe returned successfully, but the AP Pro entitlement has "
            "not been confirmed yet. Check the webhook delivery before retrying."
        )

elif payment_status == "cancelled":
    st.session_state.pop("ap_checkout_url", None)
    st.session_state.pop("ap_checkout_user", None)
    st.session_state.pop("ap_checkout_created_at", None)
    st.info("Checkout was cancelled. No subscription was started.")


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
            More daily study generations and expanded access.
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
                Get started with the core AP study tools.
            </p>
            <hr>
            <p>✓ 5 high-impact key takeaways</p>
            <p>✓ 3 MCQs + 1 SAQ</p>
            <p>✓ Simplified explanations</p>
            <p>✓ PDF and DOCX exports</p>
            <p>✓ 2 generations per day</p>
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
                More room to study with expanded daily usage.
            </p>
            <hr>
            <p>✦ Everything in Free</p>
            <p>✦ 30 generations per day</p>
            <p>✦ All three existing study modes</p>
            <p>✦ PDF and DOCX exports</p>
            <p>✦ Monthly subscription</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    st.caption(
        "Renews monthly until canceled. Cancel anytime; access continues "
        "through the end of your billing period. Refunds are subject to "
        "our refund policy and applicable law."
    )

    if is_pro:
        if pro_entitlement and pro_entitlement.get("stripe_customer_id"):
            try:
                portal_url = create_customer_portal_url(
                    pro_entitlement["stripe_customer_id"]
                )
                st.link_button(
                    "Manage Subscription",
                    portal_url,
                    type="primary",
                    use_container_width=True
                )
            except Exception as error:
                st.error(f"Couldn't prepare subscription management: {error}")

    elif not is_authenticated:
        st.info("Sign in with Google before upgrading.")

        st.button(
            "Continue with Google",
            type="primary",
            use_container_width=True,
            on_click=st.login
        )

    elif payment_status == "success":
        st.info(
            "We're verifying your Stripe subscription. Pro will activate "
            "after Stripe confirms the matching Google account and product."
        )

    elif not STRIPE_SECRET_KEY:
        st.error("Stripe is not configured. Please try again later.")

    else:
        try:
            checkout_url = get_checkout_url_for_user(
                google_user_id,
                user_email
            )
            st.link_button(
                "Upgrade to AP Study Engine Pro — $3.99/month",
                checkout_url,
                type="primary",
                use_container_width=True
            )
        except Exception as error:
            st.error(
                "Couldn't prepare Stripe Checkout. "
                f"{type(error).__name__}: {str(error)[:220]}"
            )

    if st.button("← Back to AP Study Engine", use_container_width=True):
        st.query_params.clear()
        st.session_state.pop("ap_checkout_url", None)
        st.session_state.pop("ap_checkout_user", None)
        st.session_state.pop("ap_checkout_created_at", None)
        st.rerun()

    st.stop()


with st.sidebar:
    if is_authenticated:
        st.caption(f"Signed in as {user_email}")

        if st.button("Sign out", use_container_width=True):
            st.logout()

    else:
        st.caption("Sign in when you're ready to generate a study guide.")

    st.divider()

    if not is_pro and st.button("✦ Explore Pro", use_container_width=True):
        st.query_params["page"] = "upgrade"
        st.rerun()

    with st.expander("Admin Access"):
        vip_code = st.text_input(
            "Passcode",
            type="password",
            key="vip_passcode"
        )

is_vip = bool(
    VIP_PASSCODE
    and st.session_state.get("vip_passcode", "") == VIP_PASSCODE
)

if not is_pro and st.button(
    "✦  Explore AP Study Engine Pro",
    key="upgrade_entry",
    use_container_width=True
):
    st.query_params["page"] = "upgrade"
    st.rerun()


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

    clean_title = (
        doc_title.encode("latin-1", "ignore")
        .decode("latin-1")[:55]
    )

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
            paragraph = doc.add_paragraph(style="List Bullet")

            if ":" in item and len(item.split(":")[0]) < 65:
                lead, rest = item.split(":", 1)
                run_lead = paragraph.add_run(f"{lead}:")
                run_lead.bold = True
                paragraph.add_run(rest)
            else:
                paragraph.add_run(item)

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

usage_data = None

if is_authenticated:
    try:
        usage_data = get_daily_usage(google_user_id)

    except Exception as error:
        st.error(f"Couldn't load your daily usage: {error}")
        st.stop()

    if is_vip:
        st.success("👑 **VIP MODE ACTIVE** — Unlimited PDF generations unlocked")

    else:
        used = usage_data["used"]
        daily_limit = usage_data["daily_limit"]
        remaining = max(0, daily_limit - used)

        if is_pro:
            with st.container(border=True, key="ap-pro-status-card"):
                left_col, right_col = st.columns(
                    [1.55, 1],
                    vertical_alignment="center",
                    gap="medium"
                )

                with left_col:
                    st.markdown(
                        "<div style='color:#b99aff;font-weight:800;letter-spacing:.5px;'>"
                        "✦ AP STUDY ENGINE PRO ACTIVE</div>",
                        unsafe_allow_html=True
                    )
                    st.markdown(
                        f"<div style='font-size:15px;margin-top:7px;color:#f4f1f8;'>"
                        f"{used} / {daily_limit} generations used today</div>",
                        unsafe_allow_html=True
                    )
                    st.markdown(
                        f"<div style='font-size:13px;color:#a39da8;margin-top:3px;'>"
                        f"{remaining} daily generations remaining</div>",
                        unsafe_allow_html=True
                    )

                with right_col:
                    if pro_entitlement and pro_entitlement.get("stripe_customer_id"):
                        try:
                            portal_url = create_customer_portal_url(
                                pro_entitlement["stripe_customer_id"]
                            )
                            st.link_button(
                                "Manage Subscription",
                                portal_url,
                                type="secondary",
                                use_container_width=False
                            )
                        except Exception:
                            st.caption("Subscription management unavailable")

                    st.components.v1.html(
                        """
                        <style>html, body { margin: 0; padding: 0; overflow: visible; }</style>
                        <div style="display:flex;justify-content:flex-end;align-items:center;gap:4px;white-space:nowrap;overflow:visible;font-family:sans-serif;font-size:11px;line-height:18px;color:#a39da8;padding:2px 0;">
                            <span>Resets in</span>
                            <span id="ap-vantage-countdown" style="color:#f4f1f8;font-weight:750;">--:--:--</span>
                            <span>• Midnight UTC</span>
                        </div>
                        <script>
                        function updateApCountdown() {
                            const now = new Date();
                            const reset = new Date(Date.UTC(
                                now.getUTCFullYear(), now.getUTCMonth(),
                                now.getUTCDate() + 1, 0, 0, 0
                            ));
                            let seconds = Math.max(0, Math.floor((reset - now) / 1000));
                            const hours = Math.floor(seconds / 3600);
                            seconds %= 3600;
                            const minutes = Math.floor(seconds / 60);
                            seconds %= 60;
                            const el = document.getElementById("ap-vantage-countdown");
                            if (el) {
                                el.textContent = String(hours).padStart(2, "0") + ":" +
                                    String(minutes).padStart(2, "0") + ":" +
                                    String(seconds).padStart(2, "0");
                            }
                        }
                        updateApCountdown();
                        setInterval(updateApCountdown, 1000);
                        </script>
                        """,
                        height=30,
                        scrolling=False
                    )

        else:
            st.warning(
                f"⏳ **Daily limit reached:** **0 / {daily_limit}** generations remaining. Try again tomorrow."
            )

elif is_vip:
    st.success("👑 **VIP MODE ACTIVE** — Unlimited PDF generations unlocked")

else:
    st.info(
        "Sign in with Google when you start your first generation. "
        "Free accounts get 2 generations per day."
    )


mode = st.selectbox(
    "Choose Study Mode:",
    [
        "5 High-Impact Key Takeaways",
        "AP Exam Practice Questions (3 MCQs + 1 SAQ)",
        "Simplified 'Explain Like I'm 15' Breakdown"
    ]
)

uploaded_file = st.file_uploader(
    "Upload your PDF",
    type=["pdf"],
    max_upload_size=MAX_PDF_SIZE_MB
)

if uploaded_file is not None:
    if not uploaded_file.getvalue().startswith(b"%PDF"):
        st.error("That file doesn't appear to be a valid PDF.")
        st.stop()

    if not API_KEY:
        st.error("Missing GEMINI_API_KEY! Add it to your .env file or Streamlit Secrets.")
        st.stop()

    if st.session_state.pop("daily_limit_notice", False):
        st.warning(
            "You've reached your daily generation limit. "
            "Your limit resets at midnight UTC."
        )

    if "export_fmt" not in st.session_state:
        st.session_state["export_fmt"] = "PDF"

    if "last_result" in st.session_state:
        col_gen, col_dl, col_arrow = st.columns(
            [1.6, 1.5, 0.35],
            gap="small"
        )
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
                st.session_state.get("last_mode", mode)
            )
            file_ext = "pdf"
            mime_type = "application/pdf"

        else:
            file_bytes = create_docx_bytes(
                st.session_state["last_result"],
                base_name,
                st.session_state.get("last_mode", mode)
            )
            file_ext = "docx"
            mime_type = (
                "application/vnd.openxmlformats-officedocument."
                "wordprocessingml.document"
            )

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
        if not is_authenticated and not is_vip:
            st.warning(
                "Sign in with Google to save your daily usage before generating."
            )
            st.session_state["show_login_card"] = True
            st.rerun()

        if not is_vip:
            try:
                usage_result = consume_daily_usage(google_user_id)

            except Exception as error:
                st.error(f"Couldn't update your daily usage: {error}")
                st.stop()

            if not usage_result["allowed"]:
                st.session_state["daily_limit_notice"] = True
                st.rerun()

        tmp_path = None
        gemini_file = None
        client = None

        try:
            with st.spinner("Reading PDF pages with Gemini AI..."):
                with tempfile.NamedTemporaryFile(
                    delete=False,
                    suffix=".pdf"
                ) as tmp:
                    tmp.write(uploaded_file.getvalue())
                    tmp_path = tmp.name

                client = genai.Client(api_key=API_KEY)

                with open(tmp_path, "rb") as file:
                    gemini_file = client.files.upload(
                        file=file,
                        config={"mime_type": "application/pdf"}
                    )

                prompts = {
                    "5 High-Impact Key Takeaways": (
                        "Summarize this document into 5 clear, high-impact "
                        "study bullet points. Format every bullet with a "
                        "bold topic title followed by a concise 1-2 sentence explanation."
                    ),
                    "AP Exam Practice Questions (3 MCQs + 1 SAQ)": (
                        "Based on this document, create 3 AP-style "
                        "multiple-choice questions (with answers and brief "
                        "explanations at the bottom) and 1 AP-style Short "
                        "Answer Question (SAQ) with a sample high-scoring response."
                    ),
                    "Simplified 'Explain Like I'm 15' Breakdown": (
                        "Break down the main ideas of this document in "
                        "plain, easy-to-remember language with zero textbook jargon."
                    )
                }

                response = generate_with_retry(
                    client,
                    gemini_file,
                    prompts[mode]
                )

                if not response.text:
                    raise RuntimeError(
                        "Gemini returned an empty response. Please try again."
                    )

                st.session_state["last_result"] = response.text
                st.session_state["last_filename"] = (
                    uploaded_file.name.rsplit(".", 1)[0]
                )
                st.session_state["last_mode"] = mode
                st.session_state["export_fmt"] = "PDF"

                st.rerun()

        except Exception as error:
            st.error(f"Something went wrong: {error}")

        finally:
            if gemini_file is not None and client is not None:
                try:
                    client.files.delete(name=gemini_file.name)
                except Exception:
                    pass

            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass


if st.session_state.get("show_login_card") and not is_authenticated:
    st.markdown("---")

    with st.container(border=True, key="vantage-login-card"):
        st.markdown(
            '<div class="vantage-login-kicker">SIGN IN TO SAVE YOUR USAGE</div>',
            unsafe_allow_html=True
        )

        st.markdown("### Continue with your Google account")

        st.caption(
            "Your free daily generations are connected to your account, "
            "so your usage stays saved between visits."
        )

        st.button(
            "Continue with Google",
            type="primary",
            use_container_width=True,
            on_click=st.login
        )

        st.caption(
            "No sign-in is needed to upload a PDF or explore the study modes. "
            "Sign-in is required when you generate."
        )

elif not is_authenticated and not is_vip:
    with st.container(border=True, key="vantage-login-card"):
        st.markdown(
            '<div class="vantage-login-kicker">FREE ACCOUNT · 2 GENERATIONS PER DAY</div>',
            unsafe_allow_html=True
        )

        st.markdown("### Save your daily study generations")

        st.caption(
            "Sign in with Google to keep your free daily usage connected to your account."
        )

        st.button(
            "Continue with Google",
            type="primary",
            use_container_width=True,
            on_click=st.login
        )

        st.caption(
            "You can upload a PDF and choose a study mode first. "
            "Sign-in is only required when you generate."
        )


if is_authenticated and "last_result" in st.session_state:
    st.divider()
    st.markdown(st.session_state["last_result"])
