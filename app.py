"""
app.py — Main Streamlit Application
Finance Credit Follow-Up Email Agent
-------------------------------------
Entry point for the Streamlit UI. Handles CSV upload,
displays invoice data, triggers email generation, and
allows downloading the email log.
"""

import streamlit as st


st.write("App Running Successfully")
import pandas as pd
import os
from datetime import datetime
from dotenv import load_dotenv

# Import our utility modules
from utils.overdue_checker import calculate_overdue, get_tone
from utils.email_generator import generate_email
from utils.logger import log_email, load_logs, init_log_file

# ── Load environment variables from .env ──────────────────────────────────────
load_dotenv()

# ── Page configuration ────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Finance Credit Follow-Up Agent",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Custom CSS for a clean, modern UI ────────────────────────────────────────
st.markdown("""
<style>
    /* Import Google Font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Main background */
    .stApp {
        background: linear-gradient(135deg, #0b0f19 0%, #111827 50%, #0f172a 100%);
        color: #e2e8f0;
    }

    /* Header banner */
    .header-banner {
        background: linear-gradient(90deg, #064e3b, #065f46 50%, #064e3b);
        border-radius: 20px;
    padding: 2.5rem;
    margin-bottom: 2rem;
    border: 1px solid rgba(255,255,255,0.08);
    backdrop-filter: blur(12px);
    box-shadow: 0 8px 30px rgba(0,0,0,0.35);
    }
    .header-banner h1 {
        font-size: 2rem;
        font-weight: 700;
        color: #ffffff;
        margin: 0;
    }
    .header-banner p {
        color: #d1d5db;
        margin: 0.5rem 0 0;
        font-size: 1rem;
    }

    /* Metric / info cards */
    .metric-card {
        background: #111827;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 1.2rem 1.5rem;
        text-align: center;
    }
    .metric-card .value {
        font-size: 2rem;
        font-weight: 700;
        color: #34d399;
    }
    .metric-card .label {
        font-size: 0.8rem;
        color: #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    /* Tone badge colours */
    .tone-warm       { background:#065f46; color:#6ee7b7; padding:2px 10px; border-radius:20px; font-size:0.78rem; font-weight:600; }
    .tone-polite     { background:#1e3a5f; color:#93c5fd; padding:2px 10px; border-radius:20px; font-size:0.78rem; font-weight:600; }
    .tone-formal     { background:#3b1f6b; color:#c4b5fd; padding:2px 10px; border-radius:20px; font-size:0.78rem; font-weight:600; }
    .tone-stern      { background:#7c2d12; color:#fdba74; padding:2px 10px; border-radius:20px; font-size:0.78rem; font-weight:600; }
    .tone-escalate   { background:#450a0a; color:#fca5a5; padding:2px 10px; border-radius:20px; font-size:0.78rem; font-weight:600; }

    /* Section headers */
    .section-header {
        font-size: 1.1rem;
        font-weight: 600;
        color: #e2e8f0;
        border-left: 4px solid #0d6efd;
        padding-left: 0.75rem;
        margin: 1.5rem 0 1rem;
    }

    /* Email display box */
    .email-box {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1.5rem;
        white-space: pre-wrap;
        font-size: 0.88rem;
        line-height: 1.7;
        color: #cbd5e1;
    }
    .email-client {
        font-size: 1rem;
        font-weight: 600;
        color: #38bdf8;
        margin-bottom: 0.3rem;
    }
    .email-meta {
        font-size: 0.78rem;
        color: #64748b;
        margin-bottom: 0.8rem;
    }

    /* Buttons */
    .stButton > button {
        background: linear-gradient(135deg, #059669, #047857);
        color: white;
        border: none;
        border-radius: 10px;
        padding: 0.6rem 1.5rem;
        font-weight: 600;
        font-size: 0.95rem;
        transition: all 0.2s;
        width: 100%;
    }
    .stButton > button:hover {
        background: linear-gradient(135deg, #10b981, #059669);
        transform: translateY(-1px);
        box-shadow: 0 4px 15px #0d6efd50;
    }

    /* File uploader */
    .stFileUploader {
        border: 2px dashed #334155;
        border-radius: 12px;
        padding: 1rem;
    }

    /* Dataframe styling */
    .stDataFrame {
        border-radius: 12px;
        overflow: hidden;
    }

    /* Warning / info boxes */
    .stAlert {
        border-radius: 10px;
    }

    /* Dividers */
    hr { border-color: #1e293b; }

    /* Sidebar */
    .css-1d391kg { background: #0f172a; }
</style>
""", unsafe_allow_html=True)


# ── Helper: render a tone badge ───────────────────────────────────────────────
def tone_badge(tone: str) -> str:
    mapping = {
        "Warm & Friendly":       "tone-warm",
        "Polite but Firm":       "tone-polite",
        "Formal & Serious":      "tone-formal",
        "Stern & Urgent":        "tone-stern",
        "Escalate to Finance Team": "tone-escalate",
    }
    css_class = mapping.get(tone, "tone-polite")
    return f'<span class="{css_class}">{tone}</span>'


# ── Required CSV columns ──────────────────────────────────────────────────────
REQUIRED_COLUMNS = [
    "Client Name", "Invoice Number", "Amount Due",
    "Due Date", "Email", "Followup Count"
]


# ═══════════════════════════════════════════════════════════════════════════════
#  MAIN APP
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown("""
    <div class="header-banner">
        <h1>💼 Finance Credit Follow-Up Email Agent</h1>
        <p>AI-powered overdue invoice follow-up emails with tone escalation logic</p>
    </div>
    """, unsafe_allow_html=True)

    # ── Sidebar: settings & info ───────────────────────────────────────────────
    with st.sidebar:
        st.markdown("### ⚙️ Settings")

        dry_run = st.toggle("🧪 Dry-Run Mode", value=False,
                            help="Generate mock emails without calling the AI API. Useful for testing.")

        ai_provider = st.selectbox(
            "AI Provider",
            ["OpenAI (GPT-4o)", "Google Gemini"],
            help="Select which AI API to use for email generation."
        )

        st.markdown("---")
        st.markdown("### 📊 Tone Escalation Guide")
        st.markdown("""
| Days Overdue | Tone |
|---|---|
| 1 – 7 | 🟢 Warm & Friendly |
| 8 – 14 | 🔵 Polite but Firm |
| 15 – 21 | 🟣 Formal & Serious |
| 22 – 30 | 🟠 Stern & Urgent |
| > 30 | 🔴 Escalate to Finance |
        """)

        st.markdown("---")
        st.markdown("### 🔑 API Key Status")
        openai_key = os.getenv("OPENAI_API_KEY", "")
        gemini_key = os.getenv("GEMINI_API_KEY", "")
        st.markdown(f"OpenAI: {'✅ Set' if openai_key else '❌ Not set'}")
        st.markdown(f"Gemini: {'✅ Set' if gemini_key else '❌ Not set'}")

    # ── Step 1: CSV Upload ─────────────────────────────────────────────────────
    st.markdown('<div class="section-header">📁 Step 1 — Upload Invoice CSV</div>',
                unsafe_allow_html=True)

    uploaded_file = st.file_uploader(
        "Upload your invoice CSV file",
        type=["csv"],
        help="CSV must contain: Client Name, Invoice Number, Amount Due, Due Date, Email, Followup Count"
    )

    # Provide sample download
    sample_path = os.path.join(os.path.dirname(__file__), "sample_data.csv")
    if os.path.exists(sample_path):
        with open(sample_path, "rb") as f:
            st.download_button(
                "⬇️ Download Sample CSV",
                f, "sample_data.csv", "text/csv",
                help="Download a sample CSV to see the expected format."
            )

    if uploaded_file is None:
        st.info("👆 Please upload a CSV file to get started. You can use the sample CSV above.")
        st.stop()

    # ── Parse & validate CSV ──────────────────────────────────────────────────
    try:
        df = pd.read_csv(uploaded_file)
    except Exception as e:
        st.error(f"❌ Could not read CSV file: {e}")
        st.stop()

    # Check required columns
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        st.error(f"❌ Missing required columns: {', '.join(missing)}")
        st.stop()

    # Drop rows with empty critical fields
    df.dropna(subset=["Client Name", "Invoice Number", "Amount Due", "Due Date", "Email"],
              inplace=True)
    df.reset_index(drop=True, inplace=True)

    if df.empty:
        st.warning("⚠️ No valid rows found in the CSV after cleaning.")
        st.stop()

    # ── Step 2: Overdue Calculation ───────────────────────────────────────────
    
    df = calculate_overdue(df)
    df["Tone"] = df["Overdue Days"].apply(get_tone)

    def get_priority(days):
        if days > 90:
            return "High"
        elif days > 30:
            return "Medium"
        else:
            return "Low"


    df["Priority"] = df["Overdue Days"].apply(get_priority)
    def get_risk(days):
        if days > 120:
            return "Very High Risk"
        elif days > 60:
            return "High Risk"
        elif days > 30:
            return "Medium Risk"
        else:
            return "Low Risk"


    df["Risk Score"] = df["Overdue Days"].apply(get_risk)

    # ── Step 3: Preview Table ─────────────────────────────────────────────────
    st.markdown('<div class="section-header">📋 Step 2 — Invoice Preview</div>',
                unsafe_allow_html=True)

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("📄 Total Invoices", len(df))

    with col2:
        st.metric(
            "📧 Emails To Generate",
            len(df[df["Tone"] != "Escalate to Finance Team"])
        )

    with col3:
        st.metric(
            "🚨 Escalated Cases",
            len(df[df["Tone"] == "Escalate to Finance Team"])
        )

    with col4:
        st.metric(
            "💰 Total Outstanding",
            f"₹{df['Amount Due'].sum():,.0f}"
        )
    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("📊 Financial Insights")

    highest_invoice = df.loc[df["Amount Due"].idxmax()]

    st.info(
        f"💰 Highest Outstanding Amount: ₹{highest_invoice['Amount Due']:,.2f}"
    )

    most_overdue = df.loc[df["Overdue Days"].idxmax()]

    st.warning(
        f"⚠️ Most Overdue Client: {most_overdue['Client Name']} "
        f"({most_overdue['Overdue Days']} days overdue)"
    )

    high_risk_count = len(df[df["Risk Score"] == "Very High Risk"])

    st.error(f"🚨 Very High Risk Accounts: {high_risk_count}")

    # Display preview table
    preview_df = df[[
        "Client Name", "Invoice Number", "Amount Due",
        "Due Date", "Email", "Followup Count", "Overdue Days", "Tone"
    ]].copy()
    preview_df["Amount Due"] = preview_df["Amount Due"].apply(
        lambda x: f"₹{float(x):,.2f}" if pd.notnull(x) else "N/A"
    )
    search_client = st.text_input("🔍 Search Client Name")

    if search_client:
        preview_df = preview_df[
            preview_df["Client Name"].str.contains(search_client, case=False)
        ]
    st.dataframe(preview_df, use_container_width=True, height=300)

    # ── Step 4: Generate Emails ───────────────────────────────────────────────
    st.markdown('<div class="section-header">✉️ Step 3 — Generate Follow-Up Emails</div>',
                unsafe_allow_html=True)

    if dry_run:
        st.info("🧪 **Dry-Run Mode is ON.** Mock emails will be generated (no API calls).")

    # Check API key availability (skip in dry-run)
    if not dry_run:
        provider_key = openai_key if "OpenAI" in ai_provider else gemini_key
        if not provider_key:
            provider_name = "OPENAI_API_KEY" if "OpenAI" in ai_provider else "GEMINI_API_KEY"
            st.error(f"❌ {provider_name} not found in .env file. "
                     f"Enable Dry-Run Mode or add your key.")
            st.stop()

    generate_btn = st.button("🚀 Generate Follow-Up Emails", use_container_width=True)

    if generate_btn:
        init_log_file()     # ensure log CSV exists

        results = []        # list of dicts for display
        errors  = []

        progress_bar = st.progress(0, text="Starting email generation…")
        status_text  = st.empty()

        eligible_df = df[df["Tone"] != "Escalate to Finance Team"].copy()
        escalate_df = df[df["Tone"] == "Escalate to Finance Team"].copy()

        total_to_gen = len(eligible_df)

        for i, (_, row) in enumerate(eligible_df.iterrows()):
            status_text.markdown(
                f"⚙️ Generating email for **{row['Client Name']}** "
                f"(Invoice #{row['Invoice Number']})…"
            )
            progress_bar.progress(
                (i + 1) / max(total_to_gen, 1),
                text=f"Processing {i+1} of {total_to_gen}…"
            )

            try:
                email_text = generate_email(
                    client_name    = str(row["Client Name"]),
                    invoice_number = str(row["Invoice Number"]),
                    amount_due     = float(row["Amount Due"]),
                    due_date       = str(row["Due Date"]),
                    overdue_days   = int(row["Overdue Days"]),
                    email_address  = str(row["Email"]),
                    tone           = str(row["Tone"]),
                    followup_count = int(row.get("Followup Count", 1)),
                    dry_run        = dry_run,
                    provider       = "openai" if "OpenAI" in ai_provider else "gemini",
                )

                # Log to CSV
                log_email(
                    client_name    = str(row["Client Name"]),
                    invoice_number = str(row["Invoice Number"]),
                    tone           = str(row["Tone"]),
                    email_text     = email_text,
                    status         = "Generated",
                )

                results.append({
                    "client":   row["Client Name"],
                    "invoice":  row["Invoice Number"],
                    "amount":   row["Amount Due"],
                    "overdue":  row["Overdue Days"],
                    "tone":     row["Tone"],
                    "email":    email_text,
                    "to":       row["Email"],
                })

            except Exception as e:
                errors.append(f"⚠️ {row['Client Name']} (#{row['Invoice Number']}): {e}")
                log_email(
                    client_name    = str(row["Client Name"]),
                    invoice_number = str(row["Invoice Number"]),
                    tone           = str(row["Tone"]),
                    email_text     = f"ERROR: {e}",
                    status         = "Failed",
                )

        # Log escalated rows (no email generated)
        for _, row in escalate_df.iterrows():
            log_email(
                client_name    = str(row["Client Name"]),
                invoice_number = str(row["Invoice Number"]),
                tone           = "Escalate to Finance Team",
                email_text     = "Escalated — no email generated.",
                status         = "Escalated",
            )

        progress_bar.progress(1.0, text="✅ Done!")
        status_text.empty()

        # ── Display errors ────────────────────────────────────────────────
        if errors:
            with st.expander(f"⚠️ {len(errors)} error(s) occurred", expanded=False):
                for err in errors:
                    st.warning(err)

        # ── Display escalated invoices ────────────────────────────────────
        if not escalate_df.empty:
            st.markdown("#### 🔴 Escalated Invoices (>30 days overdue)")
            st.markdown("These invoices have been logged but **no email was generated**. "
                        "Please escalate them to your Finance Team.")
            esc_display = escalate_df[
                ["Client Name", "Invoice Number", "Amount Due", "Overdue Days", "Email"]
            ].copy()
            esc_display["Amount Due"] = esc_display["Amount Due"].apply(
                lambda x: f"₹{float(x):,.2f}"
            )
            st.dataframe(esc_display, use_container_width=True)

        # ── Display generated emails ──────────────────────────────────────
        if results:
            st.markdown(
                f'<div class="section-header">📨 Generated Emails ({len(results)})</div>',
                unsafe_allow_html=True
            )
            for r in results:
                badge = tone_badge(r["tone"])
                st.markdown(f"""
                <div class="email-box">
                    <div class="email-client">👤 {r['client']}  &nbsp;|&nbsp;  Invoice #{r['invoice']}</div>
                    <div class="email-meta">
                        To: {r['to']}  &nbsp;|&nbsp;
                        Amount: ₹{float(r['amount']):,.2f}  &nbsp;|&nbsp;
                        Overdue: {r['overdue']} days  &nbsp;|&nbsp;
                        Tone: {badge}
                    </div>
                    <hr style="border-color:#334155; margin:0.75rem 0;">
                    {r['email'].replace(chr(10), '<br>')}
                </div>
                """, unsafe_allow_html=True)
        else:
            if not errors:
                st.info("No eligible invoices found to generate emails for.")

    # ── Step 5: Download Logs ─────────────────────────────────────────────────
    st.markdown('<div class="section-header">📥 Step 4 — Download Email Logs</div>',
                unsafe_allow_html=True)

    logs_df = load_logs()
    if logs_df is not None and not logs_df.empty:
        st.dataframe(logs_df, use_container_width=True, height=250)
        csv_data = logs_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label     = "⬇️ Download Email Logs (CSV)",
            data      = csv_data,
            file_name = f"email_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime      = "text/csv",
        )
    else:
        st.info("No logs yet. Generate emails first, then download the log here.")

    # ── Footer ────────────────────────────────────────────────────────────────
    st.markdown("---")

    st.markdown(
        "<center><h4>Developed by Navya Juneja 🚀</h4>"
        "<p>AI-Powered Financial Automation System</p></center>",
        unsafe_allow_html=True
    )
    st.markdown("<br><hr>", unsafe_allow_html=True)
    st.markdown(
        "<center style='color:#475569; font-size:0.8rem;'>"
        "Finance Credit Follow-Up Email Agent &nbsp;|&nbsp; "
        "Built with Streamlit + OpenAI/Gemini &nbsp;|&nbsp; "
        "Internship Project"
        "</center>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
    