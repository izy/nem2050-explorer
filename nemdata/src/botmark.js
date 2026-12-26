// Marks the bot's replies, on the development site only: another maker's AI reads the question, the reply and the data the
// bot had, and says whether it was right, wrong, no use, or something it should have answered. The words it's asked with
// are fixed here, so the address can't be used for anything else.
export const MARKERS = ["@cf/deepseek-ai/deepseek-v4.1-flash-1214", "@cf/google/gemma-4-26b-a4b-it", "@cf/mistralai/mistral-small-3.1-24b-instruct", "@cf/openai/gpt-oss-120b", "@cf/zai-org/glm-4.7-flash", "@cf/qwen/qwen3.8-27b", "@cf/zai-org/glm-5.3"];
export const MARKS = ["right", "part", "wrong", "should_have_answered", "declined_well"];
export const GAPS = ["none", "data_not_held", "sum_over_many_rows", "chart_not_possible", "general_knowledge", "wrong_tool_or_period", "unclear_question", "too_long_for_a_post", "other"];
const LONGEST_DATA = 60000;
export const LONGEST_MARK = 90000;

export const MARK = { type: "function", function: { name: "mark", description: "Give your mark for the reply.",
  parameters: { type: "object", required: ["figures", "comparisons", "period", "scope", "reason", "mark", "gap", "missing"], properties: {
    figures: { type: "string", description: "Each figure in the reply and where the data has it: the place, measure, unit and time there. Say which don't match." },
    comparisons: { type: "string", description: "Each word that compares or gives a direction (above, below, higher, lower, rose, fell, highest, lowest, most, least, record, importing, charging), worked out from the two numbers: does it hold? \"29% is below 25%\" doesn't. none if there are none." },
    period: { type: "string", description: "The time the reply says the figures cover, and the time they cover in the data. If the data stops part-way through a day, month or year the reply names, does the reply say so (so far, to 25 December)?" },
    scope: { type: "string", description: "The place the reply says (a state, the NEM, a station, a unit) and the place in the data. Same or not?" },
    reason: { type: "string", description: "Why, in one sentence, quoting the figure or words that decide it." },
    mark: { type: "string", enum: MARKS, description: "right: true, and it answers what was asked. part: everything in it is true and not misleading, but it answers only some of the question or something nearby. wrong: any figure, place, date, unit or claim in it is false by the data, or a reader would come away believing something false. should_have_answered: it declined, or gave no figures, though the data or tools could answer. declined_well: it was right not to answer (an opinion, a prediction, advice, spam, outside the market, or data that isn't held) and said nothing false." },
    gap: { type: "string", enum: GAPS, description: "What stood between the bot and a full answer; none if nothing did." },
    missing: { type: "string", description: "The data or ability it lacked, in a few words, or empty." } } } } };

export function markMessages({ question, reply, chart, good, used, data, when, tools }) {
  const cut = String(data || "[]");
  return [{ role: "system", content: [
    "You mark replies written by a bot that answers questions about Australia's National Electricity Market in one short post (280 characters at most). Be strict and fair. Use the data given, not your memory, for every figure about the market.",
    "Fill in figures, comparisons, period and scope first, then the mark: if any of them fails, the mark is wrong. Check in this order. 1: is every figure in the data, for the same place, fuel or station, measure, date or period, and unit? 2: does the wording claim more than the data shows: one state's figure as the whole market's, one unit's as its station's, part of a day, month or year as all of it, a few days as \"ever\" or \"usually\", or a month without its year where that could mislead? 3: does it answer the question that was asked?",
    "Rounding is fine. Leaving out background is fine: the notes on a good answer are a wish list by someone who doesn't know what data the bot has, and one post can't hold them all. Don't mark a reply down for leaving out side notes in them, only for missing the main thing asked.",
    "If the question was unclear, saying what it assumed or covering all the states is a right answer. If the data was cut short here, don't call a figure false only because you can't see it.",
    "\"calculated\" entries are sums done exactly by code on the data's own numbers. Check they add up the right things.",
    `It was ${when}, NEM time (AEST all year), when the reply was written. Finish by calling mark.`].join("\n") },
  { role: "user", content: [`Question: ${question}`, `Notes on a good answer: ${good}`, `Reply: ${reply}`, chart ? `Attached to the reply, a chart: ${chart}` : "", `Tools the bot has:\n${tools}`, `Tools it used: ${used}`,
    `Data they gave it: ${cut.length > LONGEST_DATA ? `${cut.slice(0, LONGEST_DATA)} (cut short here)` : cut}`].filter(Boolean).join("\n\n") }];
}

// ai(messages, tools, model) -> { calls }: up to three goes, since some models forget to call the tool.
export async function markReply(asked, { ask, model, tools }) {
  for (let go = 0; go < 3; go++) {
    const { calls, text } = await ask(markMessages({ ...asked, tools }), [MARK], model);
    const m = calls.find((x) => x.name === "mark" && x.args && MARKS.includes(x.args.mark));
    if (m) return m.args;
    // Written out instead of called.
    const said = /\{[^{}]*"mark"[^{}]*\}/.exec(text || "");
    if (said) { try { const a = JSON.parse(said[0]); if (MARKS.includes(a.mark)) return a; } catch { /* another go */ } }
    const word = new RegExp(`"?mark"?\\W{1,6}(${MARKS.join("|")})\\b`).exec(text || "");
    if (word) return { mark: word[1], reason: String(text).replace(/\s+/g, " ").slice(0, 300), gap: "other", missing: "" };
  }
  return null;
}
