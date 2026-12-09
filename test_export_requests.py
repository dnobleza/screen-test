import os
import tempfile
import unittest

import export_requests as er

EXPECTED_CSV = (
    "id,title,status\r\n"
    "R1,Updated title,open\r\n"
    'R3,"Review pump, then log",open\r\n'
)


class ExportTests(unittest.TestCase):
    def test_expected_csv(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "out.csv")
            self.assertEqual(er.main([out]), 0)
            with open(out, newline="", encoding="utf-8") as f:
                self.assertEqual(f.read(), EXPECTED_CSV)

    def test_page2_503_raises_and_writes_nothing(self):
        responses = dict(er.MOCK_RESPONSES)
        responses["/requests?page=2"] = (503, {})

        def get_503(path):
            return er.get(path, responses)

        with self.assertRaises(er.ApiError) as ctx:
            er.fetch_all(get_503)
        self.assertEqual(ctx.exception.status, 503)

        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "out.csv")
            self.assertEqual(er.main([out], get_fn=get_503), 1)
            self.assertFalse(os.path.exists(out))


if __name__ == "__main__":
    unittest.main()
