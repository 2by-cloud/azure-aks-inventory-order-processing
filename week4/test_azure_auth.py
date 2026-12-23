import json
import struct
import unittest
from unittest.mock import patch

from week4 import azure_auth


class AzureAuthTests(unittest.TestCase):
    def test_tls_and_database_guard(self):
        conn = azure_auth.connection_string("example-lab.database.windows.net")
        self.assertIn("DATABASE=week4_lab;", conn)
        self.assertIn("Encrypt=yes;TrustServerCertificate=no;", conn)
        for invalid in ("evil.example", "x.database.windows.net;UID=sa", "localhost"):
            with self.assertRaises(ValueError):
                azure_auth.connection_string(invalid)

    def test_token_format(self):
        self.assertEqual(azure_auth.pack_token("ab"), struct.pack("<I", 4) + b"a\x00b\x00")

    def test_token_cached_and_refreshed(self):
        with patch.object(azure_auth, "_token", None), patch.object(azure_auth, "_expires", 0), \
             patch.object(azure_auth.time, "time", return_value=1000) as clock, \
             patch.object(azure_auth.subprocess, "run") as run:
            run.return_value.stdout = json.dumps({"accessToken": "synthetic", "expires_on": 1500})
            self.assertEqual(azure_auth.access_token_attribute(), {1256: azure_auth.pack_token("synthetic")})
            azure_auth.access_token_attribute()
            self.assertEqual(run.call_count, 1)
            clock.return_value = 1400
            run.return_value.stdout = json.dumps({"accessToken": "replacement", "expires_on": 1900})
            self.assertEqual(azure_auth.access_token_attribute(), {1256: azure_auth.pack_token("replacement")})
            self.assertEqual(run.call_count, 2)

    def test_error_does_not_expose_cli_output(self):
        with patch.object(azure_auth, "_token", None), patch.object(azure_auth, "_expires", 0), \
             patch.object(azure_auth.subprocess, "run") as run:
            run.return_value.stdout = "sensitive-invalid-response"
            with self.assertRaises(RuntimeError) as error:
                azure_auth.access_token_attribute()
            self.assertNotIn("sensitive-invalid-response", str(error.exception))
