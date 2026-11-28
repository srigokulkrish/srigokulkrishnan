// Project enquiry endpoint: validates on the server, then hands the clean submission to Netlify Forms
// (which stores it, filters spam and emails the notification). No dependencies.
//
//   POST /.netlify/functions/enquiry   (application/x-www-form-urlencoded)
//   Accept: application/json  -> { ok: true } | { ok: false, errors: [...] }   (the site.js path)
//   otherwise                 -> 303 to /thanks.html or /contact.html?e=...    (no-JavaScript path)
//
// The allowed option lists are generated from _build/content/site.json by the build.
import options from './enquiry-options.json' with { type: 'json' };

const MAX_BODY = 20_000;
const WINDOW_MS = 10 * 60 * 1000;
const MAX_PER_WINDOW = 5;
const MIN_FILL_MS = 2500;
const hits = new Map(); // best effort: per warm function instance only

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const URL_RE = /^https?:\/\/[^\s/$.?#].[^\s]*$/i;

export function validate(form) {
  const v = (k) => (form.get(k) || '').toString().trim();
  const errors = [];
  const clean = {};

  const name = v('name');
  if (!name || name.length > 100) errors.push('name'); else clean.name = name;
  const email = v('email');
  if (!EMAIL.test(email) || email.length > 254) errors.push('email'); else clean.email = email;
  const description = v('description');
  if (description.length < 20 || description.length > 5000) errors.push('description'); else clean.description = description;

  const company = v('company').slice(0, 120);
  if (company) clean.company = company;
  const website = v('website');
  if (website) { if (website.length > 200 || !URL_RE.test(website)) errors.push('website'); else clean.website = website; }
  const problem = v('problem').slice(0, 1000);
  if (problem) clean.problem = problem;

  const pick = (key, list, field = key) => {
    const val = v(key);
    if (!val) return;
    if (!list.includes(val)) { if (!errors.includes('choice')) errors.push('choice'); return; }
    clean[field] = val;
  };
  pick('project-type', options.projectTypes);
  pick('stage', options.stages);
  pick('budget', options.budgets);
  pick('timeline', options.timelines);

  const services = form.getAll('services').map(String);
  if (services.some((s) => !options.services.includes(s))) { if (!errors.includes('choice')) errors.push('choice'); }
  else if (services.length) clean.services = services.join(', ');

  return { errors, clean };
}

function isBot(form, now) {
  if ((form.get('company-url') || '').toString().trim()) return true; // honeypot
  const started = Number(form.get('started'));
  return Number.isFinite(started) && started > 0 && now - started < MIN_FILL_MS; // filled faster than a person can
}

function limited(ip, now) {
  const list = (hits.get(ip) || []).filter((t) => now - t < WINDOW_MS);
  list.push(now);
  hits.set(ip, list);
  return list.length > MAX_PER_WINDOW;
}

function reply(wantsJson, ok, errors = []) {
  if (wantsJson) {
    return new Response(JSON.stringify(ok ? { ok: true } : { ok: false, errors }), {
      status: ok ? 200 : errors.includes('server') ? 502 : errors.includes('rate') ? 429 : 400,
      headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
    });
  }
  const to = ok ? '/thanks.html' : `/contact.html?e=${encodeURIComponent(errors.join(','))}#enquiry`;
  return new Response(null, { status: 303, headers: { Location: to, 'Cache-Control': 'no-store' } });
}

export default async (req, context) => {
  if (req.method !== 'POST') return new Response('Method not allowed', { status: 405, headers: { Allow: 'POST' } });
  const wantsJson = (req.headers.get('accept') || '').includes('application/json');
  const type = req.headers.get('content-type') || '';
  if (!type.includes('application/x-www-form-urlencoded')) return reply(wantsJson, false, ['server']);

  const raw = await req.text();
  if (raw.length > MAX_BODY) return reply(wantsJson, false, ['description']);
  const form = new URLSearchParams(raw);
  const now = Date.now();

  if (isBot(form, now)) return reply(wantsJson, true); // look successful, store nothing
  const ip = context?.ip || req.headers.get('x-nf-client-connection-ip') || 'unknown';
  if (limited(ip, now)) return reply(wantsJson, false, ['rate']);

  const { errors, clean } = validate(form);
  if (errors.length) return reply(wantsJson, false, errors);

  // Forward to Netlify Forms. Only validated fields travel; nothing else from the request is kept.
  const site = process.env.URL || new URL(req.url).origin;
  const body = new URLSearchParams({ 'form-name': 'enquiry', ...clean });
  try {
    const res = await fetch(`${site}/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: body.toString(),
      redirect: 'manual',
    });
    if (res.status >= 400) throw new Error(`forms responded ${res.status}`);
  } catch (err) {
    console.error('enquiry forward failed', err.message); // no submitted content in logs
    return reply(wantsJson, false, ['server']);
  }
  return reply(wantsJson, true);
};
