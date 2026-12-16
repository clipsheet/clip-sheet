// Sign-up endpoint for the landing page: adds the email to Kit, and tags the $7 answer.
// Netlify env var needed: KIT_API_KEY (Kit -> Settings -> Developer -> API key V4).
const KIT = "https://api.kit.com/v4";
const ok = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });

async function kit(path, opts = {}) {
  const r = await fetch(KIT + path, {
    ...opts,
    headers: { "X-Kit-Api-Key": process.env.KIT_API_KEY, "Content-Type": "application/json", Accept: "application/json" },
  });
  const t = await r.text();
  if (!r.ok) throw new Error(`Kit ${r.status}: ${t.slice(0, 200)}`);
  return t ? JSON.parse(t) : {};
}

async function tagId(name) {
  const list = await kit("/tags?per_page=1000");
  const found = (list.tags || []).find((t) => t.name === name);
  if (found) return found.id;
  return (await kit("/tags", { method: "POST", body: JSON.stringify({ name }) })).tag.id;
}

export default async (req) => {
  if (req.method !== "POST") return ok({ error: "POST only" }, 405);
  let data;
  try { data = await req.json(); } catch { return ok({ error: "bad request" }, 400); }
  const email = String(data.email || "").trim().toLowerCase();
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email) || email.length > 200) return ok({ error: "Please enter a valid email." }, 400);
  if (data.website) return ok({ ok: true }); // honeypot: bots fill hidden fields
  try {
    await kit("/subscribers", { method: "POST", body: JSON.stringify({ email_address: email }) });
    const tags = ["clip-sheet-signup"];
    const a = String(data.answer || "");
    if (["yes", "maybe", "no"].includes(a)) tags.push("would-pay-7-" + a);
    for (const name of tags) {
      const id = await tagId(name);
      await kit(`/tags/${id}/subscribers`, { method: "POST", body: JSON.stringify({ email_address: email }) });
    }
    return ok({ ok: true });
  } catch (e) {
    console.error(e);
    return ok({ error: "Something went wrong. Please try again." }, 502);
  }
};

export const config = { path: "/api/subscribe" };
