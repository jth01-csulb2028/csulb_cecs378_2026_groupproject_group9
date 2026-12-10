"""Application settings."""

import os

SECRET_KEY = os.environ["BEACHBOARD_SECRET_KEY"]
EXPORT_KEY = f"{os.environ["BEACHBOARD_SECRET_KEY"]}".encode("utf-8")