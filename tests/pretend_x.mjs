// A pretend X, for the tests of the X account (nemdata/src/xbot.js): people post, tag and reply, and it answers the calls
// that code makes as X's public documentation says X does. It can be told to fail in each way X can. Nothing here, or in
// the tests that use it, reaches X.
//
//   const X = new PretendX(now); globalThis.fetch = X.fetch;
//   const q = X.post("ann", "@NEMdata price in SA?");           a post; { to, quote, picture, long, tags } as options
//   X.remove(q.id); X.edit(q.id, "..."); X.expire();            a post taken down or changed, a sign-in that has run out
//   X.fail("send", "slow");                                     the next call of that kind fails, in one of these ways:
//     "slow"        no answer, and nothing done        "slow, but done"   the same, and it was done
//     "lost"        cut off, and nothing done          "lost, but done"   cut off after it was done
//     "unreadable"  done, but the answer is garbled    503                X's own fault; any status, or [status, detail]
//   The kinds: "read" (new posts), "send", "delete", "picture", "sign-in".

const later = (signal) => new Promise((_, no) => { const awake = setInterval(() => {}, 1000); const stop = () => { clearInterval(awake); no(signal.reason); }; if (signal.aborted) stop(); else signal.addEventListener("abort", stop); });

export class PretendX {
  constructor(now, { account = "NEMdata" } = {}) {
    Object.assign(this, { now, account, people: new Map(), posts: new Map(), calls: [], failures: [], serial: 100, renewals: 0, live: null, renewal: null, lapsed: false });
    this.me = this.person(account);
    this.fetch = this.fetch.bind(this);
  }
  person(name) { if (!this.people.has(name)) this.people.set(name, { id: String(this.people.size + 1), username: name }); return this.people.get(name); }
  who(id) { return [...this.people.values()].find((p) => p.id === id); }
  count(kind) { return this.calls.filter((c) => c === kind).length; }

  // X puts the names in the post being answered at the front of an answer to it.
  post(name, text, { to = null, quote = null, picture = false, long = null, tags = true, at = this.now } = {}) {
    const author = this.person(name), parent = to && this.posts.get(to), id = String(++this.serial);
    const front = parent && tags ? [this.who(parent.author_id).username, ...(parent.text.match(/@\w+/g) || []).map((s) => s.slice(1))].filter((n, i, all) => n !== name && all.indexOf(n) === i) : [];
    const own = text.replace(/^@\w+ /, (t) => (front.includes(t.trim().slice(1)) ? "" : t));   // tapped "reply", then typed the tag that was there already
    const p = { id, author_id: author.id, text: [...front.map((n) => `@${n}`), tags ? own : text].join(" ").trim(), created_at: new Date(at).toISOString(), conversation_id: parent ? parent.conversation_id : id, edit_history_tweet_ids: [id] };
    if (parent) { p.in_reply_to_user_id = parent.author_id; p.referenced_tweets = [{ type: "replied_to", id: to }]; }
    if (quote) (p.referenced_tweets = p.referenced_tweets || []).push({ type: "quoted", id: quote });
    if (picture) { p.attachments = { media_keys: [`3_${id}`] }; p.text = `${p.text} https://t.co/pic${id}`.trim(); }
    if (long) { p.note_tweet = { text: long }; p.text = `${long.slice(0, 270)}...`; }
    this.posts.set(id, p);
    return p;
  }
  edit(id, text) {   // a new number, and the old one stops being shown
    const old = this.posts.get(id), next = { ...old, id: String(++this.serial), text };
    next.edit_history_tweet_ids = [...old.edit_history_tweet_ids, next.id];
    if (old.conversation_id === id) next.conversation_id = next.id;
    this.posts.delete(id); this.posts.set(next.id, next);
    return next;
  }
  remove(id) { this.posts.delete(id); }
  expire() { this.live = null; }
  // What the account has posted, and to which post.
  get sent() { return [...this.posts.values()].filter((p) => p.author_id === this.me.id && p.by === "the bot").map((p) => ({ id: p.id, text: p.said, to: p.referenced_tweets[0].id, picture: !!p.attachments })); }

  fail(kind, how, times = 1) { for (let i = 0; i < times; i++) this.failures.push([kind, how]); }

  async fetch(url, init = {}) {
    url = new URL(String(url));
    const path = url.pathname.replace(/^\/2/, ""), body = init.body, kind = path === "/oauth2/token" ? "sign-in" : path === "/tweets" ? "send" : path === "/media/upload" ? "picture" : path.endsWith("/mentions") ? "read" : init.method === "DELETE" && path.startsWith("/tweets/") ? "delete" : "other";
    if (url.origin !== "https://api.x.com") throw new Error(`unexpected ${url}`);
    this.calls.push(kind);
    await new Promise((ok) => setTimeout(ok, 2));   // so runs at the same time do overlap
    const i = this.failures.findIndex(([k]) => k === kind), how = i < 0 ? null : this.failures.splice(i, 1)[0][1];
    const say = (status, o, headers = {}) => new Response(JSON.stringify(o), { status, headers });
    if (typeof how === "number" || Array.isArray(how)) { const [status, detail = "X says no", headers = {}] = [].concat(how); return say(status, { title: "Error", detail, status }, headers); }
    if (how === "slow") return later(init.signal);
    if (how === "lost") throw new TypeError("fetch failed");
    const r = this.answer(kind, path, url.searchParams, body, init.headers || {}, say);
    if (how === "slow, but done") return later(init.signal);
    if (how === "lost, but done") throw new TypeError("fetch failed");
    if (how === "unreadable") return new Response("<html>", { status: 200 });
    return r;
  }

  answer(kind, path, q, body, headers, say) {
    if (kind === "sign-in") {
      const f = Object.fromEntries(new URLSearchParams(body));
      // A renewal token works once.
      if (this.lapsed || (f.grant_type === "refresh_token" && f.refresh_token !== this.renewal)) return say(400, { error: "invalid_request", error_description: "Value passed for the token was invalid." });
      this.renewals++;
      [this.live, this.renewal] = [`access${this.renewals}`, `renewal${this.renewals}`];
      return say(200, { access_token: this.live, refresh_token: this.renewal, expires_in: 7200 });
    }
    if (!this.live || headers.Authorization !== `Bearer ${this.live}`) return say(401, { title: "Unauthorized", detail: "Unauthorized", status: 401 });
    if (path === "/users/me") return say(200, { data: { id: this.me.id, username: this.account } });
    if (kind === "read") return say(200, this.mentions(q));
    if (kind === "picture") return say(200, { data: { id: `7${this.serial}` } });
    if (kind === "send") return this.reply(JSON.parse(body), say);
    if (kind === "delete") { const id = path.split("/").pop(), p = this.posts.get(id); if (!p || p.author_id !== this.me.id) return say(404, { title: "Not Found", detail: "Not Found", status: 404 }); this.posts.delete(id); return say(200, { data: { deleted: true } }); }
    throw new Error(`unexpected ${path}`);
  }

  // Newest first; only the fields and the expansions asked for; the posts these ones answer or quote, where they can still be seen.
  mentions(q) {
    const fields = new Set(["id", "text", "edit_history_tweet_ids", ...(q.get("tweet.fields") || "").split(",")]), expand = (q.get("expansions") || "").split(",");
    const shown = (p) => Object.fromEntries(Object.entries(p).filter(([k]) => fields.has(k)));
    const after = Number(q.get("since_id") || 0), from = Date.parse(q.get("start_time") || 0) || 0, tag = new RegExp(`@${this.account}\\b`, "i");
    const all = [...this.posts.values()].filter((p) => p.author_id !== this.me.id && Number(p.id) > after && Date.parse(p.created_at) >= from && tag.test((p.note_tweet || p).text)).sort((a, b) => b.id - a.id);
    const start = Number((q.get("pagination_token") || "p0").slice(1)), size = Number(q.get("max_results") || 10), page = all.slice(start, start + size);
    if (!page.length) return { meta: { result_count: 0 } };
    const refs = [...new Set(page.flatMap((p) => (p.referenced_tweets || []).map((r) => r.id)))];
    return { data: page.map(shown), includes: { ...(expand.includes("author_id") ? { users: [...new Set(page.map((p) => p.author_id))].map((id) => this.who(id)) } : {}), ...(expand.includes("referenced_tweets.id") ? { tweets: refs.filter((id) => this.posts.has(id)).map((id) => shown(this.posts.get(id))) } : {}) },
      ...(refs.some((id) => !this.posts.has(id)) ? { errors: refs.filter((id) => !this.posts.has(id)).map((id) => ({ resource_id: id, resource_type: "tweet", title: "Not Found Error", detail: `Could not find tweet with referenced_tweets.id: [${id}].`, type: "https://api.x.com/2/problems/resource-not-found" })) } : {}),
      meta: { result_count: page.length, newest_id: page[0].id, oldest_id: page[page.length - 1].id, ...(start + size < all.length ? { next_token: `p${start + size}` } : {}) } };
  }

  // X takes a reply only to a post that's still there and whose writer has tagged or quoted the account.
  reply(o, say) {
    const to = (o.reply || {}).in_reply_to_tweet_id, parent = this.posts.get(to), no = (detail) => say(403, { title: "Forbidden", detail, type: "about:blank", status: 403 });
    if (!parent) return no("You attempted to reply to a Tweet that is deleted or not visible to you.");
    const quoted = (parent.referenced_tweets || []).some((r) => r.type === "quoted" && (this.posts.get(r.id) || {}).author_id === this.me.id);
    if (!new RegExp(`@${this.account}\\b`, "i").test((parent.note_tweet || parent).text) && !quoted) return no("Reply to this conversation is not allowed because you have not been mentioned or otherwise engaged by the author of the post you are replying to.");
    if ([...o.text].length > 280) return no("Your Tweet text is too long.");
    const p = this.post(this.account, o.text, { to, picture: !!o.media });
    Object.assign(p, { by: "the bot", said: o.text });
    return say(201, { data: { id: p.id, text: o.text, edit_history_tweet_ids: [p.id] } });
  }
}
