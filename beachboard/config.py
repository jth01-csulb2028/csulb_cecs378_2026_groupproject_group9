"""Application settings."""

"""
    Announced Secret Management Flaw:
    The keys are hardcoded, meaning anyone with access to the
    codebase (e.g., the GitHub repository) can obtain the secret keys.

    The Fix:
    Store secret keys in environment variables instead of hardcoding
    them in the source code. The application retrieves the keys from
    the server's environment at runtime.
"""

import os

SECRET_KEY = f"{os.getenv('BEACHBOARD_SECRET_KEY')}"
EXPORT_KEY = f"{os.getenv('BEACHBOARD_SECRET_KEY')}".encode("utf-8")
