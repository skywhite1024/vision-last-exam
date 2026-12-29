from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from evaluate import GT, LIMIT, grade, measure, accept


def perfect():
    return {k: [[x // 2, y // 2] for x, y in points] for k, points in GT.items()}


class Census(unittest.TestCase):
    def test_archived_submissions(self):
        root = Path(__file__).resolve().parent
        for batch, count in (("blind", 5), ("retest", 10)):
            folder = root / batch
            runs = json.loads((folder / "runs.json").read_bytes())["runs"]
            self.assertEqual(len(runs), count)
            for i, row in enumerate(runs, 1):
                with self.subTest(batch=batch, run=i):
                    raw = (folder / row.get("file", f"answer-{i}.json")).read_bytes()
                    self.assertEqual(sha256(raw).hexdigest(), row["answer_sha256"])
                    expected = row.get("report")
                    if expected is None:
                        expected = json.loads((folder / f"grading-{i}.json").read_bytes())
                    self.assertTrue(expected["valid"])
                    self.assertEqual(grade(raw), expected)

    def test_reference(self):
        self.assertEqual(grade(json.dumps(perfect()).encode())["reward"], 1)
        self.assertEqual(grade(json.dumps({k: [] for k in GT}).encode())["reward"], 0)

    def test_non_greedy_and_one_to_one(self):
        self.assertEqual(measure([[116, 100], [100, 100]], [[200, 200], [266, 200]])["matched"], 2)
        self.assertEqual(measure([[99, 100], [101, 100]], [[200, 200]])["matched"], 1)
        self.assertEqual(measure([[124, 100]], [[200, 200]])["matched"], 1)
        self.assertEqual(measure([[124, 101]], [[200, 200]])["matched"], 0)

    def test_limits(self):
        self.assertTrue(accept(80, 100, 100))
        self.assertFalse(accept(79, 100, 100))
        self.assertFalse(accept(100, 111, 100))
        self.assertTrue(accept(90, 90, 100))
        self.assertFalse(accept(89, 89, 100))

    def test_integer_edges_and_size(self):
        pts = [[32 + i, 991] for i in range(512)]
        self.assertTrue(grade(json.dumps({**perfect(), "01": pts}).encode())["valid"])
        too_many = pts + [[991, 32]]
        self.assertFalse(grade(json.dumps({**perfect(), "01": too_many}).encode())["valid"])
        raw = json.dumps(perfect()).encode().ljust(LIMIT)
        self.assertEqual(grade(raw)["reward"], 1)
        self.assertFalse(grade(raw + b" ")["valid"])
        self.assertEqual(measure([[32, 32]], [[113, 64]])["matched"], 0)
        self.assertEqual(measure([[32, 32]], [[111, 64]])["matched"], 1)

    def test_count_gate_is_per_photo(self):
        for drop, expected in [(14, 1), (15, 0)]:
            obj = perfect()
            obj["01"] = obj["01"][drop:]
            self.assertEqual(grade(json.dumps(obj).encode())["reward"], expected)
        self.assertTrue(accept(88, 110, 100))
        self.assertFalse(accept(87, 110, 100))

    def test_cli_failure_contract(self):
        entry = Path(__file__).resolve().parents[1]/"tests/test.sh"
        good = json.dumps(perfect()).encode()
        payloads = [None, b"", b"{", b"\xff", b"\xef\xbb\xbf"+good,
                    b'{"01":[],'+good[1:], b'{"01 ":[],'+good[1:],
                    b'{"extra":null,'+good[1:], b" "*(LIMIT+1)]
        for token in (b"true", b"null", b"NaN", b"Infinity", b"-Infinity",
                      b"32.0", b"32e0", b'"32"', b"9"*5000):
            left, right = good.split(b"[[", 1)
            payloads.append(left+b"[["+token+b","+right.split(b",", 1)[1])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for i, data in enumerate(payloads):
                out = root/str(i)
                if data is not None:
                    (root/"answer.json").write_bytes(data)
                env = dict(os.environ, VLE_WORKSPACE_DIR=temp, VLE_LOG_DIR=str(out),
                           VLE_PYTHON=sys.executable)
                subprocess.run(["bash",entry],check=True,env=env,timeout=10)
                self.assertEqual((out/"reward.txt").read_text().strip(),"0")
                self.assertEqual(json.loads((out/"report.json").read_bytes()),
                                 {"valid":False,"reward":0})
                self.assertFalse((out/"reward.json").exists())

    def test_invalid(self):
        good = json.dumps(perfect()).encode()
        for raw in [
            b"",
            b"[]",
            b"{}",
            b"null",
            b"\xff",
            b"[" * 1000,
            good[:-1],
            good + b" " * LIMIT,
            b'{"01":[],' + good[1:],
            b'{"01 ":[],' + good[1:],
            b'{"bad":NaN,' + good[1:],
        ]:
            self.assertEqual(grade(raw), {"valid": False, "reward": 0})
        for invalid in [
            None,
            [[32, 32], [32, 32]],
            [[32, 32]] * 513,
            [[31, 80]],
            [[False, 50]],
            [[32, 32.0]],
            [[32, 992]],
            [[32, "48"]],
        ]:
            self.assertFalse(grade(json.dumps({**perfect(), "01": invalid}).encode())["valid"])


if __name__ == "__main__":
    unittest.main()
