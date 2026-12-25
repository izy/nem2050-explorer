"""The bot's replies (nemdata/src/bot.js), with a fake model and fake tools: a reply goes out only if every number in it
is in what the tools returned, under the field it names, and the rules (length, links, tags) are kept."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

HARNESS = r"""
const b = await import(process.argv[1]);
const now = Date.parse("2026-12-25T10:00:00Z"), nem = b.nemNow(now), out = { nem };
const DATA = [{ answer: { from: "2026-12-24", to: "2026-12-24", rows: [{ region: "Queensland", average_price: 107.97, lowest_price: -33.4, highest_price: 15100.5, highest_at: "2026-12-24 17:55", station: "Hornsdale 2" }],
  solar_mw: 12389, renewable_share: 0.6031, revenue: 4210345.6 } }];
const f = (shown, value, field) => ({ shown, value, field });
const c = (text, figures, q = "how did queensland go yesterday?") => b.checkReply({ text, figures }, DATA, q, nem);
out.check = {
  good: c("Queensland averaged $108/MWh on 24 December 2026.", [f("$108", 107.97, "average_price")]),
  time: c("It hit $15,100/MWh at 5:55 pm on 24 December.", [f("$15,100", 15100.5, "highest_price")]),
  negative: c("The lowest was -$33/MWh on 24 December.", [f("-$33", -33.4, "lowest_price")]),
  gw: c("Rooftop and solar farms reached 12.4 GW.", [f("12.4 GW", 12389, "solar_mw")]),
  share: c("Renewables were 60% of generation.", [f("60%", 0.6031, "renewable_share")]),
  millions: c("It earned $4.2 million.", [f("$4.2 million", 4210345.6, "revenue")]),
  name: c("Hornsdale 2 averaged $108/MWh.", [f("$108", 107.97, "average_price")]),
  path: c("Queensland averaged $108/MWh.", [f("$108", 107.97, "answer.rows[0].average_price")]),
  invented: c("Queensland averaged $95/MWh.", [f("$95", 95, "average_price")]),
  wrongField: c("The highest was $108/MWh.", [f("$108", 107.97, "highest_price")]),
  misrounded: c("Queensland averaged $110/MWh.", [f("$110", 107.97, "average_price")]),
  unlisted: c("Queensland averaged $108/MWh, up 12%.", [f("$108", 107.97, "average_price")]),
  wrongDate: c("Queensland averaged $108/MWh on 23 December 2026.", [f("$108", 107.97, "average_price")]),
  wrongTime: c("It hit $15,100/MWh at 6:05 pm.", [f("$15,100", 15100.5, "highest_price")]),
  wrongYear: c("Queensland averaged $108/MWh in 2019.", [f("$108", 107.97, "average_price")]),
  askedYear: c("Queensland averaged $108/MWh in 2019.", [f("$108", 107.97, "average_price")], "what about 2019?"),
  link: c("Queensland averaged $108/MWh. See nemdata.gencost2050.au", [f("$108", 107.97, "average_price")]),
  tag: c("@someone Queensland averaged $108/MWh.", [f("$108", 107.97, "average_price")]),
  long: c(`Queensland averaged $108/MWh. ${"x".repeat(270)}`, [f("$108", 107.97, "average_price")]),
  empty: c("", []),
  noTool: b.checkReply({ text: "Hello.", figures: [] }, [], "hi", nem),
};
out.clean = b.cleanQuestion("@NEMdata what's the\nprice in SA? https://t.co/abc @someone_else thanks");
const tools = b.botTools();
out.prompt = b.systemPrompt(nem, tools).length;
out.tools = { names: [...tools.keys()], nulls: [...tools.values()].flatMap((t) => Object.values(t.function.parameters.properties)).filter((p) => !p.type || p.type === "null" || (p.enum || []).includes(null)).length };
// A whole conversation: a tool, a reply that fails the check, then one that passes.
const say = (name, args) => ({ choices: [{ message: { tool_calls: [{ id: "a", function: { name, arguments: JSON.stringify(args) } }] } }], usage: { prompt_tokens: 100, completion_tokens: 10 } });
const run = async (steps, post = "@NEMdata qld price yesterday?") => { const seen = [], asked = [], given = []; const r = await b.answerQuestion(post, { now, tools,
  ai: async (messages, offered) => { seen.push(messages.length); given.push(offered.map((t) => t.function.name)); out.lastMessages = JSON.parse(JSON.stringify(messages)); return steps[Math.min(seen.length, steps.length) - 1]; },
  call: async (name, args) => { asked.push([name, args]); return { structuredContent: { answer: DATA[0].answer, credit: "x" } }; } }); return { ...r, asked, given }; };
const open = say("open_tools", { names: ["prices", "nonsense"] });
const get = say("prices", { region: "qld", from: "2026-12-24", detail: "daily", page: null });
out.twoGoes = await run([open, get, say("send_reply", { answerable: true, text: "Queensland averaged $95/MWh.", figures: [f("$95", 95, "average_price")] }),
  say("send_reply", { answerable: true, text: "Queensland averaged $108/MWh on 24 December.", figures: [f("$108", 107.97, "average_price")] })]);
out.neverRight = await run([open, get, say("send_reply", { answerable: true, text: "Queensland averaged $95/MWh.", figures: [f("$95", 95, "average_price")] })]);
out.cannot = await run([say("send_reply", { answerable: false, text: "", figures: [] })]);
out.chatty = await run([{ response: "It was about $108." }]);
out.noQuestion = await run([get], "@NEMdata");
out.shape = b.readModel({ tool_calls: [{ name: "prices", arguments: { region: "sa" } }], response: "" });
out.long = b.forModel({ structuredContent: { answer: { prices: Array(9000).fill(100.25) } } });
out.wrapped = b.forModel({ content: [{ text: JSON.stringify({ error: "No such region" }) }] });
// The trial address: on the development site only, with our own header, inside its budget.
const req = (body, headers = { "X-Nemdata-Test": "t" }) => new Request("https://x/api/bot-try", { method: "POST", headers, body: JSON.stringify(body) });
out.prod = (await b.serveBotTry(req({ question: "price?" }), { AI: {} }, null, now)).status;
out.noHeader = (await b.serveBotTry(req({ question: "price?" }, {}), { SITE_ENV: "dev", AI: {} }, null, now)).status;
out.badModel = (await b.serveBotTry(req({ question: "price?", model: "@cf/x/y" }), { SITE_ENV: "dev", AI: {} }, null, now)).status;
let ran = 0;
out.uncounted = (await b.serveBotTry(req({ question: "price?" }), { SITE_ENV: "dev", AI: { async run() { ran++; } } }, null, now)).status;
out.ranUncounted = ran;
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node isn't here")
class Bot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = subprocess.run(["node", "--input-type=module", "-e", HARNESS, (ROOT / "nemdata" / "src" / "bot.js").as_uri()],
                             capture_output=True, text=True, timeout=120)
        assert run.returncode == 0, run.stderr[-3000:]
        cls.out = json.loads(run.stdout.strip().splitlines()[-1])

    def test_replies_the_data_backs_pass(self):
        for name in ("good", "time", "negative", "gw", "share", "millions", "name", "path", "askedYear"):
            self.assertEqual(self.out["check"][name], [], name)

    def test_replies_it_does_not_back_fail(self):
        for name in ("invented", "wrongField", "misrounded", "unlisted", "wrongDate", "wrongTime", "wrongYear", "link", "tag", "long", "empty", "noTool"):
            self.assertTrue(self.out["check"][name], name)

    def test_the_question_loses_tags_and_links(self):
        self.assertEqual(self.out["clean"], "what's the price in SA? thanks")

    def test_the_tools_are_the_servers_own_and_one_to_finish(self):
        t = self.out["tools"]
        self.assertEqual(self.out["twoGoes"]["given"][:2], [["open_tools", "send_reply"], ["prices", "open_tools", "send_reply"]], "a tool is given in full once it's opened")
        self.assertLess(self.out["prompt"], 10000, "sent every time the model is asked")
        self.assertIn("prices", t["names"])
        self.assertNotIn("model_2050", t["names"], "a model of 2050, not the market's records")
        self.assertEqual(t["nulls"], 0, "plain types only")

    def test_a_reply_that_fails_is_never_sent(self):
        good = self.out["twoGoes"]
        self.assertTrue(good["ok"])
        self.assertIn("$108", good["text"])
        self.assertEqual(good["asked"][0], ["prices", {"region": "qld", "from": "2026-12-24", "detail": "daily"}], "empty arguments are left out")
        self.assertEqual(good["usage"]["calls"], 4)
        bad = self.out["neverRight"]
        self.assertFalse(bad["ok"])
        self.assertIsNone(bad["text"])
        self.assertEqual(bad["why"], "failed the check")
        self.assertFalse(self.out["chatty"]["ok"])
        self.assertFalse(self.out["noQuestion"]["ok"])

    def test_what_the_data_cannot_answer_gets_the_fixed_line(self):
        self.assertFalse(self.out["cannot"]["ok"])
        self.assertIn("link in bio", self.out["cannot"]["text"])

    def test_model_shapes_and_long_answers(self):
        self.assertEqual(self.out["shape"]["calls"][0]["args"], {"region": "sa"})
        self.assertIn("too long", self.out["long"]["error"])
        self.assertEqual(self.out["wrapped"]["error"], "No such region")

    def test_the_trial_is_shut_in_production_and_without_a_budget(self):
        self.assertEqual([self.out["prod"], self.out["noHeader"], self.out["badModel"]], [404, 404, 400])
        self.assertEqual(self.out["uncounted"], 429, "no AI when its spending can't be counted")
        self.assertEqual(self.out["ranUncounted"], 0)


if __name__ == "__main__":
    unittest.main()
