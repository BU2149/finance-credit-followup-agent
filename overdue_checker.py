from datetime import datetime
import pandas as pd


def calculate_overdue(df):

    # Convert due date column safely
    df["Due Date"] = pd.to_datetime(df["Due Date"], errors="coerce")

    today = pd.Timestamp.today()

    # Calculate overdue days
    df["Overdue Days"] = (today - df["Due Date"]).dt.days

    return df


def get_tone(overdue_days):

    if overdue_days <= 7:
        return "Warm & Friendly"

    elif overdue_days <= 14:
        return "Polite but Firm"

    elif overdue_days <= 21:
        return "Formal & Serious"

    elif overdue_days <= 30:
        return "Stern & Urgent"

    else:
        return "Escalate to Finance Team"


def get_tone_description(tone):

    descriptions = {
        "Warm & Friendly": "Use a warm and polite reminder tone.",
        "Polite but Firm": "Use a polite but slightly firm tone.",
        "Formal & Serious": "Use a serious and professional tone.",
        "Stern & Urgent": "Use a strict and urgent tone.",
        "Escalate to Finance Team": "No email required. Escalate manually."
    }

    return descriptions.get(tone, "")