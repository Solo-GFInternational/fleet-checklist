/*
  Tidies the run sheet's Area and Destination values, and makes the app's suggestion lists from them.

  1. Capitals: every Area (Run Sheets) and Destination (Run Sheet Details, the Title column) is
     written in Title Case: spaces tidied, then each word, and each part after a "-", "/" or "(",
     starts with a capital and the rest is lower case ("NADI  town" -> "Nadi Town",
     "lautoka-ba" -> "Lautoka-Ba", "mh (nadi)" -> "Mh (Nadi)"). A part that starts with a number keeps
     its letters in capitals ("12b" -> "12B"), except 1st / 2nd / 3rd / 4th …
     Words in KEEP_UPPER stay in capitals ("MH", "RB", "FMF" …): the dry run lists words that look
     like acronyms so you can add them before changing anything.
  2. Suggestions: it prints two named formulas, nfRunAreas and nfRunDests, with every tidied value
     (one per place, ignoring capitals). Paste them into Power Apps Studio → App → Formulas (replace the
     two old lines) and publish: the run sheet suggests from them as the driver types (scrRunSheet).
     They're also copied to the clipboard. Places stay out of git: they only live in the app.

  Safety:
    - A trip that hasn't been emailed yet (Status Open, Time returned and End mileage filled in, Submission
      Emailed not Yes) is NOT changed: changing it would start the Run Sheet - Submission email flow.
      INCLUDE_UNEMAILED = true changes them too (only if you know those emails should go out).
    - Nothing else is changed. Each changed row gets a new version (Modified by you).
    - Safe to run again: rows already tidy are skipped. Re-run it (and paste the formulas again)
      whenever you want new places in the suggestions, e.g. once a month.

  How to run:
    1. Open the Fleet Operations SharePoint site in Edge or Chrome, signed in as a site Owner.
    2. F12 → Console, paste this whole file, Enter. (Type "allow pasting" first if asked.)
    3. Leave DRY_RUN = true the first time: it lists every change (before → after, with row counts)
       and the possible acronyms. Add any to KEEP_UPPER and run the dry run again until it looks right.
    4. Set DRY_RUN = false, paste again. Copy the text between the ===== lines if anything fails.
    5. Paste the formulas it prints into App → Formulas, then Save and Publish.
*/
(async () => {
  // ------------------------------------------------------------------ SETTINGS
  const DRY_RUN = true;
  const KEEP_UPPER = [];           // words that stay in capitals, e.g. ['MH', 'RB', 'FMF']
  const INCLUDE_UNEMAILED = false;
  const RUNS = 'Run Sheets';
  const STOPS = 'Run Sheet Details';
  const EMAILED_TITLE = 'Submission Emailed';   // display name of the email flow's Yes/No column
  // ------------------------------------------------------------------

  const web = _spPageContextInfo.webAbsoluteUrl;
  const J = 'application/json;odata=verbose';
  const enc = s => encodeURIComponent(String(s).replace(/'/g, "''"));
  const list = t => `${web}/_api/web/lists/getbytitle('${enc(t)}')`;
  const get = async url => {
    const r = await fetch(url, { headers: { Accept: J } });
    if (!r.ok) throw new Error(`${r.status} ${(await r.text()).slice(0, 300)}`);
    return (await r.json()).d;
  };
  const all = async url => { let d = await get(url), rows = d.results; while (d.__next) { d = await get(d.__next); rows = rows.concat(d.results); } return rows; };
  const out = [];
  out.push = (...l) => { l.forEach(x => console.log(x)); return Array.prototype.push.apply(out, l); };
  out.push(DRY_RUN ? 'DRY RUN (nothing changed). Set DRY_RUN = false to make the changes.' : 'CHANGING (keep this tab open until the closing ===== line)');

  const keep = new Set(KEEP_UPPER.map(w => w.toUpperCase()));
  const capPart = p => {
    if (!p) return p;
    if (keep.has(p.replace(/[^A-Za-z0-9&]/g, '').toUpperCase())) return p.toUpperCase();
    const low = p.toLowerCase();
    const i = low.search(/[a-z0-9]/);              // first letter or digit, after any quote or bracket
    if (i < 0) return low;
    if (/[0-9]/.test(low[i])) return /^\d+(st|nd|rd|th)$/.test(low.slice(i)) ? low : low.toUpperCase();   // 12B, but 1st
    return low.slice(0, i) + low[i].toUpperCase() + low.slice(i + 1);
  };
  // split on spaces, and inside a word on - / ( keeping them; each part capitalised on its own
  const tidy = v => {
    if (v == null) return v;
    const s = String(v).replace(/\s+/g, ' ').trim();
    return s.split(' ').map(w => w.split(/([-\/(])/).map((p, i) => i % 2 ? p : capPart(p)).join('')).join(' ');
  };

  // ---- read
  const emailedField = (await get(`${list(RUNS)}/fields?$select=InternalName&$filter=Title eq '${enc(EMAILED_TITLE)}'`)).results[0];
  const emailed = emailedField ? emailedField.InternalName : null;
  if (!emailed) out.push(`NOTE: no "${EMAILED_TITLE}" column on ${RUNS}: every Open trip with Time returned and End mileage counts as not emailed, so it is skipped.`);
  const runInfo = await get(`${list(RUNS)}?$select=ListItemEntityTypeFullName`);
  const stopInfo = await get(`${list(STOPS)}?$select=ListItemEntityTypeFullName`);
  const runs = await all(`${list(RUNS)}/items?$select=ID,Title,Area,Status,TimeReturned,EndMileage${emailed ? ',' + emailed : ''}&$top=5000`);
  const stops = await all(`${list(STOPS)}/items?$select=ID,Title&$top=5000`);
  out.push(`Read ${runs.length} trips and ${stops.length} stops.`);

  const pending = r => (r.Status && (r.Status.Value || r.Status)) === 'Open' && r.TimeReturned && r.EndMileage != null && !(emailed && r[emailed] === true);
  // changes: [{list, id, field, from, to, skip}]
  const changes = [];
  runs.forEach(r => { const to = tidy(r.Area); if (r.Area && to !== r.Area) changes.push({ list: RUNS, type: runInfo.ListItemEntityTypeFullName, id: r.ID, field: 'Area', from: r.Area, to, skip: !INCLUDE_UNEMAILED && pending(r) }); });
  stops.forEach(s => { const to = tidy(s.Title); if (s.Title && to !== s.Title) changes.push({ list: STOPS, type: stopInfo.ListItemEntityTypeFullName, id: s.ID, field: 'Title', from: s.Title, to, skip: false }); });

  // ---- possible acronyms: short all-capital words in values that aren't all capitals
  const caps = {};
  runs.map(r => r.Area).concat(stops.map(s => s.Title)).filter(Boolean).forEach(v => {
    if (v === v.toUpperCase()) return;            // all capitals: can't tell
    v.split(/[\s\-\/()]+/).forEach(w => { if (/^[A-Z&]{2,4}$/.test(w) && !keep.has(w)) caps[w] = (caps[w] || 0) + 1; });
  });
  const capList = Object.entries(caps).sort((a, b) => b[1] - a[1]);
  if (capList.length) out.push(`Possible acronyms (written in capitals inside mixed-case names). Add the real ones to KEEP_UPPER: ${capList.map(([w, n]) => `${w} (${n})`).join(', ')}`);

  // ---- summary of changes, grouped by before -> after
  for (const [name, field] of [[RUNS, 'Area'], [STOPS, 'Destination']]) {
    const mine = changes.filter(c => c.list === name);
    const groups = {};
    mine.forEach(c => { const k = `${c.from} → ${c.to}`; groups[k] = groups[k] || { n: 0, skip: 0 }; groups[k].n++; if (c.skip) groups[k].skip++; });
    out.push(`${field} (${name}): ${mine.length} rows to change, ${Object.keys(groups).length} different values` +
      (mine.some(c => c.skip) ? `, ${mine.filter(c => c.skip).length} skipped (trip not emailed yet)` : ''));
    console.groupCollapsed(`${field}: before → after (rows)`);
    Object.entries(groups).sort().forEach(([k, g]) => console.log(`  ${k} (${g.n}${g.skip ? `, ${g.skip} skipped` : ''})`));
    console.groupEnd();
  }

  // ---- write
  if (!DRY_RUN) {
    const digest = (await (await fetch(`${web}/_api/contextinfo`, { method: 'POST', headers: { Accept: J } })).json()).d.GetContextWebInformation.FormDigestValue;
    const todo = changes.filter(c => !c.skip);
    let done = 0, failed = 0;
    for (let i = 0; i < todo.length; i += 5) {
      await Promise.all(todo.slice(i, i + 5).map(async c => {
        const r = await fetch(`${list(c.list)}/items(${c.id})`, {
          method: 'POST', body: JSON.stringify({ __metadata: { type: c.type }, [c.field]: c.to }),
          headers: { Accept: J, 'Content-Type': J, 'X-RequestDigest': digest, 'X-HTTP-Method': 'MERGE', 'IF-MATCH': '*' },
        });
        if (r.ok) done++; else { failed++; out.push(`FAILED ${c.list} row ${c.id} "${c.from}" → "${c.to}" (${r.status}) ${(await r.text()).slice(0, 200)}`); }
      }));
      if ((i / 5) % 20 === 19) console.log(`… ${done} of ${todo.length} changed`);
    }
    out.push(`Changed ${done} rows${failed ? `, ${failed} FAILED (listed above)` : ''}.`);
  }

  // ---- suggestion lists for the app: every tidied value, once each (ignoring capitals), A to Z
  const distinct = vals => {
    const m = new Map();
    vals.filter(v => v && v.trim()).forEach(v => { const k = v.toLowerCase(); if (!m.has(k)) m.set(k, v); });
    return [...m.values()].sort((a, b) => a.localeCompare(b));
  };
  const areas = distinct(runs.map(r => tidy(r.Area)));
  const dests = distinct(stops.map(s => tidy(s.Title)));
  const fx = vals => '[' + (vals.length ? vals : ['']).map(v => `"${v.replace(/"/g, '""')}"`).join(', ') + ']';
  const formulas = `// Run sheet suggestions (scrRunSheet), made by scripts/tidy_run_places.js on ${new Date().toLocaleDateString('en-CA')}. Replace both lines when you re-run it.\n` +
    `nfRunAreas = ${fx(areas)};\nnfRunDests = ${fx(dests)};`;
  out.push(`Suggestions: ${areas.length} areas, ${dests.length} destinations` + (DRY_RUN ? ' (as they will be after the changes)' : '') + '.');
  let copied = false;
  try { copy(formulas); copied = true; } catch (e) { /* copy() only exists in the DevTools console */ }
  console.log('===== App > Formulas (paste these lines, replacing the old nfRunAreas / nfRunDests) =====');
  console.log(formulas);
  out.push(copied ? 'The formulas are on your clipboard: paste them into Power Apps Studio → App → Formulas.'
    : 'Copy the formulas printed above into Power Apps Studio → App → Formulas.');
  console.log('=====\n' + out.join('\n') + '\n=====');
})().catch(e => console.error('Tidy stopped:', e.message));
