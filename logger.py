"""
utils/logger.py
---------------
Handles reading and writing to the email_logs.csv file.
Each generated (or escalated) email is logged with a timestamp and status.
"""

import os
import csv
import pandas as pd
from datetime import datetime

# Path to the log file — relative to the project root
LOG_FILE = os.path.join(os.path.dirname(__file__), "..", "email_logs.csv")

# Column names for the log CSV
LOG_COLUMNS = [
    "Timestamp",
    "Client Name",
    "Invoice Number",
    "Tone",
    "Status",
    "Generated Email",
]


def init_log_file() -> None:
    """
    Creates the email_logs.csv file with headers if it
    doesn't already exist.

    This is called once before any logging begins so that
    the file is always ready for appending.
    """
    log_path = os.path.abspath(LOG_FILE)

    if not os.path.exists(log_path):
        with open(log_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=LOG_COLUMNS)
            writer.writeheader()
        print(f"[logger] Created log file: {log_path}")


def log_email(
    client_name: str,
    invoice_number: str,
    tone: str,
    email_text: str,
    status: str = "Generated",
) -> None:
    """
    Appends a single email log entry to the CSV file.

    Parameters
    ----------
    client_name    : Name of the client.
    invoice_number : Invoice reference number.
    tone           : Email tone used (or 'Escalated').
    email_text     : The full generated email, or an error/note.
    status         : 'Generated', 'Failed', or 'Escalated'.
    """
    log_path = os.path.abspath(LOG_FILE)

    # Ensure the file exists (in case init wasn't called)
    init_log_file()

    row = {
        "Timestamp":       datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Client Name":     client_name,
        "Invoice Number":  invoice_number,
        "Tone":            tone,
        "Status":          status,
        "Generated Email": email_text.replace("\n", " | "),  # Flatten for CSV
    }

    try:
        with open(log_path, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=LOG_COLUMNS)
            writer.writerow(row)
    except Exception as e:
        print(f"[logger] Warning: Could not write log entry — {e}")


def load_logs() -> pd.DataFrame | None:
    """
    Reads and returns the email_logs.csv as a Pandas DataFrame.

    Returns None if the file doesn't exist or is empty.
    """
    log_path = os.path.abspath(LOG_FILE)

    if not os.path.exists(log_path):
        return None

    try:
        df = pd.read_csv(log_path)
        if df.empty:
            return None
        return df
    except Exception as e:
        print(f"[logger] Warning: Could not read log file — {e}")
        return None


def clear_logs() -> None:
    """
    Clears all log entries by recreating the file with only headers.
    Useful for testing or resetting the application state.
    """
    log_path = os.path.abspath(LOG_FILE)
    with open(log_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=LOG_COLUMNS)
        writer.writeheader()
    print(f"[logger] Log file cleared: {log_path}")