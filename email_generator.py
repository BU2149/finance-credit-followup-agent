"""
utils/email_generator.py
------------------------
Generates follow-up emails using OpenAI GPT or Google Gemini.
In dry-run mode, returns a realistic mock email without API calls.
"""

import os
from utils.overdue_checker import get_tone_description


# ── Dry-run mock template ──────────────────────────────────────────────────────
DRY_RUN_TEMPLATE = """Subject: Follow-Up: Invoice #{invoice_number} — Payment Due

Dear {client_name},

I hope this message finds you well.

This is a follow-up regarding Invoice #{invoice_number} for the amount of ₹{amount_due:,.2f},
which was due on {due_date}. As of today, the payment is {overdue_days} day(s) overdue.

[DRY-RUN MODE — This is a mock email. Tone: {tone}]

We kindly request you to process the payment at your earliest convenience.

Please find the invoice details below:
  • Invoice Number : #{invoice_number}
  • Amount Due     : ₹{amount_due:,.2f}
  • Due Date       : {due_date}
  • Days Overdue   : {overdue_days}

If you have already made the payment, please disregard this notice and share
the payment confirmation at your convenience.

For any queries, please don't hesitate to contact our Finance team.

Thank you for your prompt attention to this matter.

Warm regards,
Finance & Accounts Team
[Your Company Name]
finance@yourcompany.com | +91-XXXX-XXXXXX
"""


def _build_prompt(
    client_name: str,
    invoice_number: str,
    amount_due: float,
    due_date: str,
    overdue_days: int,
    email_address: str,
    tone: str,
    followup_count: int,
) -> str:
    """
    Builds the text prompt that is sent to the AI API.

    Parameters are all invoice/context details.
    Returns a complete prompt string.
    """
    tone_desc = get_tone_description(tone)
    ordinal = _ordinal(followup_count)

    prompt = f"""You are a professional finance accounts executive writing a credit follow-up email.

TASK:
Write a {ordinal} follow-up email to collect an overdue invoice payment.

TONE INSTRUCTION:
{tone_desc}

INVOICE DETAILS:
- Client Name     : {client_name}
- Invoice Number  : #{invoice_number}
- Amount Due      : ₹{amount_due:,.2f}
- Due Date        : {due_date}
- Days Overdue    : {overdue_days} days
- Recipient Email : {email_address}
- Follow-Up Count : {followup_count} (this is the {ordinal} reminder)

REQUIREMENTS:
1. Start with a subject line in the format: "Subject: <subject here>"
2. Address the client by their name.
3. Clearly mention the invoice number, amount due, due date, and days overdue.
4. Include a clear and professional call-to-action (CTA) asking for payment.
5. Keep the email between 150–250 words.
6. Do NOT include placeholder text like [Your Name] — use generic professional sign-offs.
7. End with a professional sign-off from "Finance & Accounts Team".
8. Match the tone exactly as instructed above.
9. Do NOT add any explanation before or after the email — output ONLY the email text.

Write the email now:"""

    return prompt


def _ordinal(n: int) -> str:
    """Returns '1st', '2nd', '3rd', '4th', etc. for a given integer."""
    if 11 <= (n % 100) <= 13:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


# ── OpenAI Generation ──────────────────────────────────────────────────────────

def _generate_with_openai(prompt: str) -> str:
    """
    Calls OpenAI ChatCompletion API with the given prompt.
    Uses the OPENAI_API_KEY from environment variables.

    Returns the generated email as a string.
    """
    try:
        from openai import OpenAI  # openai >= 1.0
    except ImportError:
        raise ImportError(
            "openai package not installed. Run: pip install openai"
        )

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY is not set in your .env file.")

    client = OpenAI(api_key=api_key)

    response = client.chat.completions.create(
        model    = "gpt-4o-mini",   # Cost-effective and capable model
        messages = [
            {
                "role": "system",
                "content": (
                    "You are a professional finance executive specialising in "
                    "accounts receivable and credit follow-up communications. "
                    "You write clear, professional, and tone-appropriate emails."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        max_tokens  = 600,
        temperature = 0.7,   # Slight creativity while remaining professional
    )

    return response.choices[0].message.content.strip()


# ── Gemini Generation ──────────────────────────────────────────────────────────

def _generate_with_gemini(prompt: str) -> str:
    """
    Calls Google Gemini API with the given prompt.
    Uses the GEMINI_API_KEY from environment variables.

    Returns the generated email as a string.
    """
    try:
        import google.generativeai as genai
    except ImportError:
        raise ImportError(
            "google-generativeai package not installed. "
            "Run: pip install google-generativeai"
        )

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set in your .env file.")

    genai.configure(api_key=api_key)

    model    = genai.GenerativeModel("gemini-1.5-flash")  # Fast and capable
    response = model.generate_content(
        prompt,
        generation_config=genai.types.GenerationConfig(
            max_output_tokens = 600,
            temperature       = 0.7,
        ),
    )

    return response.text.strip()


# ── Main Public Function ───────────────────────────────────────────────────────

def generate_email(
    client_name: str,
    invoice_number: str,
    amount_due: float,
    due_date: str,
    overdue_days: int,
    email_address: str,
    tone: str,
    followup_count: int = 1,
    dry_run: bool = False,
    provider: str = "openai",
) -> str:
    """
    Generates a follow-up email for an overdue invoice.

    Parameters
    ----------
    client_name    : Full name of the client/company.
    invoice_number : The invoice reference number.
    amount_due     : Amount outstanding (float).
    due_date       : Due date as a string (e.g. '2024-12-01').
    overdue_days   : Number of days the invoice is overdue.
    email_address  : Recipient's email address (for context).
    tone           : One of the 4 tone strings from overdue_checker.
    followup_count : How many follow-ups have been sent so far.
    dry_run        : If True, returns a mock email (no API call).
    provider       : 'openai' or 'gemini'.

    Returns
    -------
    str
        The complete follow-up email text.

    Raises
    ------
    ValueError
        If the tone is 'Escalate to Finance Team'.
    RuntimeError
        If email generation fails for any reason.
    """

    # Guard: never generate for escalated invoices
    if tone == "Escalate to Finance Team":
        raise ValueError(
            f"Invoice #{invoice_number} is escalated (>30 days). "
            "Email generation skipped."
        )

    # Validate amount
    if amount_due <= 0:
        raise ValueError(f"Invalid amount_due ({amount_due}) for invoice #{invoice_number}.")

    # ── Dry-Run Mode ───────────────────────────────────────────────────────────
    if dry_run:
        return DRY_RUN_TEMPLATE.format(
            client_name    = client_name,
            invoice_number = invoice_number,
            amount_due     = amount_due,
            due_date       = due_date,
            overdue_days   = overdue_days,
            tone           = tone,
        )

    # ── Build prompt ───────────────────────────────────────────────────────────
    prompt = _build_prompt(
        client_name    = client_name,
        invoice_number = invoice_number,
        amount_due     = amount_due,
        due_date       = due_date,
        overdue_days   = overdue_days,
        email_address  = email_address,
        tone           = tone,
        followup_count = followup_count,
    )

    # ── Call the selected AI provider ──────────────────────────────────────────
    try:
        if provider == "gemini":
            return _generate_with_gemini(prompt)
        else:
            return _generate_with_openai(prompt)

    except Exception as e:
        raise RuntimeError(
            f"Email generation failed for {client_name} (#{invoice_number}): {e}"
        ) from e