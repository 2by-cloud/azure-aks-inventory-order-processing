"""Passwordless Azure SQL connection settings; tokens stay in process memory."""
import json
import re
import struct
import subprocess
import threading
import time

SQL_COPT_SS_ACCESS_TOKEN = 1256
_lock = threading.Lock()
_token = None
_expires = 0


def connection_string(server):
    # Accept only the public Azure SQL logical-server DNS form, not arbitrary
    # ODBC settings or untrusted destinations for the database access token.
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.database\.windows\.net", server):
        raise ValueError("Set WEEK4_AZURE_SQL_SERVER to the Azure SQL server FQDN")
    return ("DRIVER={ODBC Driver 18 for SQL Server};"
            f"SERVER=tcp:{server},1433;DATABASE=week4_lab;"
            "Encrypt=yes;TrustServerCertificate=no;")


def pack_token(token):
    encoded = token.encode("utf-16-le")
    return struct.pack("<I", len(encoded)) + encoded


def access_token_attribute():
    global _token, _expires
    with _lock:
        if _token is None or _expires <= time.time() + 120:
            try:
                result = subprocess.run(
                    ["az", "account", "get-access-token", "--resource",
                     "https://database.windows.net/", "--output", "json", "--only-show-errors"],
                    check=True, capture_output=True, text=True, timeout=60,
                )
                data = json.loads(result.stdout)
                token, expires = pack_token(data["accessToken"]), int(data["expires_on"])
                if expires <= time.time() + 120:
                    raise ValueError("Token expires too soon")
            except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
                # Never surface CLI stdout/stderr or the access token.
                raise RuntimeError("Azure SQL token unavailable; check az login and the active tenant") from None
            _token, _expires = token, expires
        return {SQL_COPT_SS_ACCESS_TOKEN: _token}
