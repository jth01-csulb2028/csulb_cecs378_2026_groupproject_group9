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
import base64

SECRET_KEY = os.environ["BEACHBOARD_SECRET_KEY"]
EXPORT_KEY = base64.b64decode(os.environ["BEACHBOARD_EXPORT_KEY"], validate=True)
