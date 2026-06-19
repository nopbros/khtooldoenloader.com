"""
Utility functions extracted from Main.py for testability.

These pure/near-pure functions encapsulate the core logic used by
the SocialMediaManagerUI without depending on tkinter or the GUI.
"""

import csv
import json
import os
import random
import string
from datetime import datetime


# ---------------------------------------------------------------------------
# Password generation
# ---------------------------------------------------------------------------

PASSWORD_CHARS = string.ascii_letters + string.digits + "!@#$%^&*"
DEFAULT_PASSWORD_LENGTH = 14


def generate_password(length=DEFAULT_PASSWORD_LENGTH):
    """Return a random password of the given *length*."""
    if length <= 0:
        return ""
    return "".join(random.choices(PASSWORD_CHARS, k=length))


# ---------------------------------------------------------------------------
# Email generation
# ---------------------------------------------------------------------------

EMAIL_DOMAINS = ["@tempmail.com", "@inbox.lv", "@proton.me", "@catchall.net"]


def generate_email(name=None):
    """Build a temporary email address.

    If *name* is provided it is used as the prefix (spaces replaced with dots,
    lower-cased) with a random numeric suffix.  Otherwise a random 8-char
    prefix is used.
    """
    if name:
        prefix = name.replace(" ", ".").lower() + str(random.randint(10, 999))
    else:
        prefix = "".join(random.choices(string.ascii_lowercase, k=8))
    return f"{prefix}{random.choice(EMAIL_DOMAINS)}"


# ---------------------------------------------------------------------------
# Proxy parsing
# ---------------------------------------------------------------------------

def parse_proxy(proxy_line, protocol="HTTP/HTTPS"):
    """Parse a single proxy line and return a ``(proxy_url, proxy_dict)`` tuple.

    Supported formats:
      - ``ip:port:user:pass``
      - ``ip:port``

    Returns ``(None, None)`` for malformed lines.
    """
    prefix = "socks5" if protocol == "SOCKS5" else "http"
    parts = proxy_line.strip().split(":")

    if len(parts) == 4:
        ip, port, user, pw = parts
        proxy_url = f"{prefix}://{user}:{pw}@{ip}:{port}"
    elif len(parts) == 2:
        ip, port = parts
        proxy_url = f"{prefix}://{ip}:{port}"
    else:
        return None, None

    proxy_dict = {"http": proxy_url, "https": proxy_url}
    return proxy_url, proxy_dict


# ---------------------------------------------------------------------------
# Settings persistence
# ---------------------------------------------------------------------------

def save_settings(config, filepath="config.json"):
    """Persist *config* dict to *filepath* as JSON.  Returns True on success."""
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=4)
        return True
    except Exception:
        return False


def load_settings(filepath="config.json"):
    """Load settings from *filepath*.  Returns the dict, or ``None`` on error."""
    if not os.path.exists(filepath):
        return None
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# CSV account persistence
# ---------------------------------------------------------------------------

CSV_HEADER = ["Date", "Platform", "Name", "Email", "Password"]


def save_account_to_csv(platform, name, email, password, filepath="accounts.csv"):
    """Append one account row to the CSV file.

    Creates the file with a header row when it does not yet exist.
    Returns True on success, False otherwise.
    """
    if not any([name, password, email]):
        return False

    file_exists = os.path.isfile(filepath)
    try:
        with open(filepath, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(CSV_HEADER)
            writer.writerow([
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                platform,
                name,
                email,
                password,
            ])
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Name generation helper (locale mapping)
# ---------------------------------------------------------------------------

COUNTRY_LOCALE_MAP = {
    "United States": "en_US",
    "United Kingdom": "en_GB",
    "Canada": "en_CA",
    "Germany": "de_DE",
}


def get_faker_locale(country):
    """Return the Faker locale string for a given country name."""
    return COUNTRY_LOCALE_MAP.get(country, "en_US")
