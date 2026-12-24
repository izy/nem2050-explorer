"""A whole year where an MCP tool takes months (nemdata/src/mcp.js wholeYears): AI agents often ask "from 2009 to 2026"."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HARNESS = r"""
const m = await import(process.argv[1]);
const takes = (from) => ({ inputSchema: { properties: { from: { description: from }, to: { description: "Last" } } } });
const months = takes("First day (YYYY-MM-DD) or month (YYYY-MM)."), days = takes("Optional: the first day, YYYY-MM-DD (NEM time)."), clock = takes("Optional: the same as start (its earlier name).");
const y = m.wholeYears;
process.stdout.write(JSON.stringify([y(months, { region: "sa", from: "2009", to: "2026" }), y(months, { from: "2024" }), y(months, { from: "2024-07", to: "2025" }),
  y(months, { from: "2024-07-01", to: "2024-07-02" }), y(days, { from: "2024" }), y(clock, { from: "1600" }), y(months, {}), y({ inputSchema: { properties: {} } }, { from: "2024" }), y(months, { from: "20245" })]));
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class WholeYears(unittest.TestCase):
    def test_a_year_is_january_to_december_where_months_are_taken(self):
        run = subprocess.run(["node", "--input-type=module", "-e", HARNESS, (ROOT / "nemdata/src/mcp.js").as_uri()], capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr[-2000:])
        self.assertEqual(json.loads(run.stdout), [{"region": "sa", "from": "2009-01", "to": "2026-12"}, {"from": "2024-01", "to": "2024-12"}, {"from": "2024-07", "to": "2025-12"},
                                                  {"from": "2024-07-01", "to": "2024-07-02"}, {"from": "2024"}, {"from": "1600"}, {}, {"from": "2024"}, {"from": "20245"}])


if __name__ == "__main__":
    unittest.main()
