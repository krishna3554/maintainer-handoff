import os
import unittest
from unittest.mock import patch
from handoff.meko import backend_mode, URL, LOCAL_URL

class BackendConfigTests(unittest.TestCase):
    def test_cloud_default(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(backend_mode(),'live-meko')
            self.assertEqual(URL,'https://mcp.mekodata.ai/mcp')
    def test_explicit_loopback_only(self):
        with patch.dict(os.environ, {'MEKO_LOCAL':'1','MEKO_URL':'https://untrusted.example/'},clear=True):
            self.assertEqual(backend_mode(),'live-meko-oss')
            self.assertEqual(LOCAL_URL,'http://127.0.0.1:17777/mcp')
