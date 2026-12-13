from pathlib import Path
import subprocess
import sys
import unittest

from npc_knowledge_check import InputError, check_trace, parse_trace

HERE = Path(__file__).resolve().parent


def event(id_, kind, tick, npc="mira", fact="ferry.closed"):
    return {"id": id_, "kind": kind, "tick": tick, "npc": npc, "fact": fact}


class KnowledgeTests(unittest.TestCase):
    def test_delivery_must_precede_citation(self):
        trace = {"version": 1, "events": [
            event("late", "reference", 11), event("same", "reference", 10),
            event("early", "reference", 9), event("delivery", "delivery", 10),
        ]}
        self.assertEqual(check_trace(trace), [
            ("early", "mira", "ferry.closed", 9, 10),
            ("same", "mira", "ferry.closed", 10, 10),
        ])

    def test_delivery_is_actor_and_fact_specific(self):
        trace = {"version": 1, "events": [
            event("delivery", "delivery", 1), event("other-actor", "reference", 2, "oren"),
            event("other-fact", "reference", 2, fact="ferry.fee")
        ]}
        self.assertTrue(all(row[-1] is None for row in check_trace(trace)))
        self.assertEqual(len(check_trace(trace)), 2)

    def test_multiple_deliveries_keep_earliest(self):
        trace = {"version": 1, "events": [
            event("repeat", "delivery", 4), event("citation", "reference", 3),
            event("first", "delivery", 1),
        ]}
        self.assertEqual(check_trace(trace), [])

    def test_rejects_bad_shape_values_and_duplicate_ids(self):
        for trace in [
            [],
            {"version": True, "events": []},
            {"version": 1, "events": [], "extra": None},
            {"version": 1, "events": "not a list"},
            {"version": 1, "events": [event("bad", "reference", True)]},
            {"version": 1, "events": [event("bad", "reference", -1)]},
            {"version": 1, "events": [event("bad", "guess", 1)]},
            {"version": 1, "events": [event("bad", "reference", 1, " ")]},
            {"version": 1, "events": [event("dup", "delivery", 1), event("dup", "reference", 2)]},
        ]:
            with self.subTest(trace=trace), self.assertRaises(InputError):
                check_trace(trace)

    def test_rejects_duplicate_json_keys_and_nonfinite_constants(self):
        for text in ['{"version":1,"version":1,"events":[]}', '{"events":NaN}']:
            with self.subTest(text=text), self.assertRaises(InputError):
                parse_trace(text)

    def test_cli_exit_codes_and_output(self):
        def run(path):
            return subprocess.run(
                [sys.executable, str(HERE / "npc_knowledge_check.py"), str(path)],
                capture_output=True, text=True, check=False,
            )
        clean = run(HERE / "examples/ferry_clean.json")
        self.assertEqual((clean.returncode, clean.stdout.strip()), (0, "OK: 0 early or unsupported references."))
        leaky = run(HERE / "examples/ferry_leak.json")
        self.assertEqual(leaky.returncode, 1)
        self.assertIn("report-too-soon", leaky.stdout)
        bad = run(HERE / "does-not-exist.json")
        self.assertEqual(bad.returncode, 2)
        self.assertIn("Input error", bad.stderr)


if __name__ == "__main__":
    unittest.main()
