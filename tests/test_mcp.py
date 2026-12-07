"""python -m unittest discover -s tests"""
import asyncio
import base64
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp.server.fastmcp.exceptions import ToolError  # noqa: E402

from test_engine import NOTICE  # noqa: E402
from test_matcher import store  # noqa: E402

from src.api.mcp_server import create_server  # noqa: E402


def call(server, name, **args):
    return asyncio.run(server.call_tool(name, args))


def structured(out):
    return out[1] if isinstance(out, tuple) else json.loads(out[0].text)


class McpTest(unittest.TestCase):
    def setUp(self):
        self.s = store(NOTICE)
        self.m = create_server(self.s)

    def test_three_tools_are_listed(self):
        names = {t.name for t in asyncio.run(self.m.list_tools())}
        self.assertEqual(names, {"verify_notice", "lookup_memo", "notice_status"})

    def test_verify_lookup_status(self):
        self.assertEqual(structured(call(self.m, "verify_notice", text=NOTICE))["verdict"], "MATCHES_OFFICIAL")
        found = structured(call(self.m, "lookup_memo", memo="০৫.০০.০০০০.১৪৭.১১.০১৪.২৫.০৬"))["notices"]
        self.assertEqual(len(found), 1)
        st = structured(call(self.m, "notice_status", notice_id=found[0]["notice_id"]))
        self.assertTrue(st["in_force"])
        self.assertEqual(len(st["versions"]), 1)

    def test_bad_input_is_an_error_not_a_verdict(self):
        for args in ({}, {"file_base64": "not base64!"},
                     {"file_base64": base64.b64encode(b"hello").decode()}):
            with self.assertRaises(ToolError):
                call(self.m, "verify_notice", **args)
        with self.assertRaises(ToolError):
            call(self.m, "notice_status", notice_id="bd/none/x")


if __name__ == "__main__":
    unittest.main()
