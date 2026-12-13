/*
  Photo check: finds checklists and run sheets whose photos in Fleet Photos don't match what was expected.
  READ ONLY: it changes nothing in SharePoint.

  Run sheets (the main check). For each trip in Run Sheets that has a RunKey:
    - every stop in Run Sheet Details (RunSheetID = the trip) should have one photo per invoice,
      Item "Stop N · Invoice k" for k = 1 … the stop's NoofInvoices, found in Fleet Photos by RunKey;
    - the trip's NoofStops and NoofInvoicePhotos should match what is there.
  Checklists. For each Fleet Checklist row, photos found by RecordID (Source List "Fleet Checklist"):
    - the 20 items every truck needs, Plug Wire on a Frozen truck, Tyre 1 … N (N = the truck's
      "Number of tyres" in GF Fleet Trucks, 6 if blank), and at least one "Accident k" when
      "No new dents or cracks" was answered No.
    - Sticker photos (COF, truck service, blower km) are needed only when the truck had no date or km
      on record at the time, which the checklist doesn't show, so they're listed but never "missing".
    - Defect photos and items with older wording are listed as "other", not as problems.

  Two or more files for the same item are shown as "copies", with their file sizes:
    - same size → almost certainly a duplicate (the same photo saved twice; delete the newer one);
    - different sizes → a retake (a run sheet invoice can be retaken after it uploaded; the email uses the newest).
  A checklist photo has no retakes once it's uploading, so copies there are always duplicates.

  Results are for photos in SharePoint now: a checklist or run submitted in the last hour may still be
  uploading from the driver's phone, so check those again later before chasing anyone.

  The checklist's expected items are copied from scripts/checklist_items.json (14 Dec 2026).
  When items, photo rules or wording change there, update EXPECTED below.

  How to run:
    1. Open the Fleet Operations SharePoint site in Edge or Chrome.
    2. F12 → Console, paste this whole file, Enter. (Type "allow pasting" first if asked.)
    3. Wait for the closing ===== line. Problems are printed as a table, then each one in detail.
    4. DOWNLOAD_CSV = true also saves the full result (every record, OK or not) to your Downloads folder.
*/
(async () => {
  // ------------------------------------------------------------------ SETTINGS
  const DAYS = 14;                 // look at records created in the last DAYS days
  const CHECK_RUNS = true;
  const CHECK_CHECKLISTS = true;
  const MAX_RECORDS = 500;         // newest N of each list at most (one page; raise DAYS and this together)
  const SHOW_OK = false;           // true = also list records with nothing wrong
  const DOWNLOAD_CSV = false;
  const PHOTOS = 'Fleet Photos';
  const RUNS = 'Run Sheets';
  const STOPS = 'Run Sheet Details';
  const CHECKLISTS = 'Fleet Checklist';
  const TRUCKS = 'GF Fleet Trucks';
  const EXPECTED = {               // from scripts/checklist_items.json (photoSlots), 14 Dec 2026
    all: ["Driver's licence", 'Odometer reading (km)', 'Cabin clean and tidy', 'Floor mats in cabin', 'Fuel card in truck',
      'Fire extinguisher mounted, serviceable and in date', 'First aid kit in truck and stocked',
      'Traffic / Reflector cones in truck', 'Net / gross weight plate photo', 'Truck floor clean and undamaged',
      'Engraved trolley in truck', 'Spare tyre in truck, good condition', 'Engraved spare-tyre winder in truck',
      'Engraved jack in truck and working', 'Engraved wheel brace in truck', 'Engraved pipe in truck',
      'Front', 'Rear', 'Left', 'Right'],
    frozen: ['Plug Wire available in truck (Freezer)'],
    stickers: ['COF expiry date', 'Blower service due (km)', 'Truck service due date'],
    defaultTyres: 6, maxTyres: 12,
  };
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
  const all = async url => {           // follows __next paging
    let rows = [], d = await get(url);
    rows = rows.concat(d.results);
    while (d.__next) { d = await get(d.__next); rows = rows.concat(d.results); }
    return rows;
  };
  const choice = v => (v && typeof v === 'object') ? (v.Value ?? '') : (v ?? '');
  const norm = s => String(s || '').replace(/[\s-]/g, '').toUpperCase();
  const day = s => s ? new Date(s).toLocaleDateString('en-NZ', { day: '2-digit', month: 'short', year: 'numeric' }) : '';
  const kb = n => `${Math.round((Number(n) || 0) / 1024)} KB`;
  const since = new Date(Date.now() - DAYS * 86400000);
  const oneHourAgo = new Date(Date.now() - 3600000);
  const results = [];                  // {Kind, ID, Truck, Date, Expected, Found, Problems[], Notes[]}

  // Photos with the given filter, as {item: [{name, size, created}]}
  const photoSel = '$select=ID,Item,PhotoType,SourceList,RecordID,RunKey,FileLeafRef,Created,File/Length&$expand=File&$top=1000';
  const byItem = rows => {
    const m = {};
    rows.forEach(p => (m[p.Item || '(no item)'] = m[p.Item || '(no item)'] || []).push(
      { name: p.FileLeafRef, size: p.File ? p.File.Length : 0, created: p.Created }));
    return m;
  };
  const copiesText = (item, files) => {
    const sizes = new Set(files.map(f => f.size));
    const kind = sizes.size < files.length ? 'DUPLICATE (same size)' : 'retake (different sizes)';
    return `${item}: ${files.length} copies, ${kind}: ` +
      files.map(f => `${f.name} ${kb(f.size)} ${new Date(f.created).toLocaleTimeString()}`).join(' | ');
  };
  // small batches, so a few hundred records don't take minutes
  const inBatches = async (rows, size, fn) => { for (let i = 0; i < rows.length; i += size) await Promise.all(rows.slice(i, i + size).map(fn)); };

  console.log('=====');
  console.log(`Photo check: records from the last ${DAYS} days (since ${day(since)}). Read only.`);

  // ---------------------------------------------------------------- run sheets
  if (CHECK_RUNS) {
    const runs = ((await get(`${list(RUNS)}/items?$select=ID,Title,RunDate,Created,RunKey,NoofStops,NoofInvoicePhotos,Status&$orderby=ID desc&$top=${MAX_RECORDS}`)).results)
      .filter(r => new Date(r.Created) >= since);
    const noKey = runs.filter(r => !r.RunKey).length;
    console.log(`Run sheets: ${runs.length}` + (noKey ? ` (${noKey} without a RunKey are skipped: made before invoice photos were tagged)` : ''));
    await inBatches(runs.filter(r => r.RunKey), 5, async r => {
      const res = { Kind: 'Run sheet', ID: r.ID, Truck: r.Title, Date: day(r.RunDate || r.Created), Expected: 0, Found: 0, Problems: [], Notes: [] };
      try {
        const stops = await all(`${list(STOPS)}/items?$select=ID,StopOrder,NoofInvoices,Title&$filter=RunSheetID eq ${r.ID}&$top=500`);
        const photos = byItem((await all(`${list(PHOTOS)}/items?${photoSel}&$filter=RunKey eq '${enc(r.RunKey)}'`))
          .filter(p => choice(p.PhotoType) === 'Invoice'));
        const expectedItems = new Set();
        stops.sort((a, b) => a.StopOrder - b.StopOrder).forEach(s => {
          const n = Number(s.NoofInvoices) || 0;
          const missing = [];
          for (let k = 1; k <= n; k++) {
            const item = `Stop ${s.StopOrder} · Invoice ${k}`;
            expectedItems.add(item);
            if (!photos[item]) missing.push(k);
          }
          if (missing.length) res.Problems.push(`Stop ${s.StopOrder} (${s.Title || 'no destination'}): missing invoice ${missing.join(', ')} of ${n}`);
        });
        res.Expected = expectedItems.size;
        res.Found = Object.keys(photos).filter(i => expectedItems.has(i)).length;
        Object.entries(photos).forEach(([item, files]) => {
          if (files.length > 1) (files.some((f, i) => files.findIndex(g => g.size === f.size) !== i) ? res.Problems : res.Notes).push(copiesText(item, files));
          if (!expectedItems.has(item)) res.Notes.push(`Photo for a stop or invoice that isn't on the run: ${item} (${files.length})`);
        });
        if (r.NoofStops != null && Number(r.NoofStops) !== stops.length)
          res.Problems.push(`Trip says ${r.NoofStops} stops, Run Sheet Details has ${stops.length}`);
        if (r.NoofInvoicePhotos != null && Number(r.NoofInvoicePhotos) !== res.Expected)
          res.Notes.push(`Trip's NoofInvoicePhotos is ${r.NoofInvoicePhotos}; its stops add up to ${res.Expected} invoices`);
        if (new Date(r.Created) > oneHourAgo && res.Problems.length) res.Notes.push('Submitted in the last hour: photos may still be uploading from the phone.');
      } catch (e) { res.Problems.push(`Couldn't check: ${e.message}`); }
      results.push(res);
    });
  }

  // ---------------------------------------------------------------- checklists
  if (CHECK_CHECKLISTS) {
    const trucks = {};
    (await all(`${list(TRUCKS)}/items?$select=Title,TruckType,NoOfTyres&$top=500`))
      .forEach(t => (trucks[norm(t.Title)] = { type: choice(t.TruckType), tyres: t.NoOfTyres }));
    const checks = ((await get(`${list(CHECKLISTS)}/items?$select=ID,Created,field_1,field_2,AccidentDamage&$orderby=ID desc&$top=${MAX_RECORDS}`)).results)
      .filter(c => new Date(c.Created) >= since);
    console.log(`Checklists: ${checks.length}`);
    await inBatches(checks, 5, async c => {
      const res = { Kind: 'Checklist', ID: c.ID, Truck: c.field_1, Date: day(c.Created), Expected: 0, Found: 0, Problems: [], Notes: [] };
      try {
        const t = trucks[norm(c.field_1)];
        if (!t) res.Notes.push(`Truck "${c.field_1}" isn't in ${TRUCKS}: assumed not Frozen, ${EXPECTED.defaultTyres} tyres`);
        const frozen = t && t.type === 'Frozen';
        const tyres = Math.min(Number(t && t.tyres) || EXPECTED.defaultTyres, EXPECTED.maxTyres);
        const need = EXPECTED.all.concat(frozen ? EXPECTED.frozen : [], Array.from({ length: tyres }, (_, i) => `Tyre ${i + 1}`));
        const photos = byItem((await all(`${list(PHOTOS)}/items?${photoSel}&$filter=RecordID eq ${c.ID}`))
          .filter(p => choice(p.SourceList) === CHECKLISTS));
        const missing = need.filter(i => !photos[i]);
        const accidentNo = choice(c.AccidentDamage) === 'No';
        const accident = Object.keys(photos).filter(i => /^Accident \d+$/.test(i));
        if (accidentNo && !accident.length) missing.push('Accident photo (answered No to "No new dents or cracks")');
        res.Expected = need.length + (accidentNo ? 1 : 0);
        res.Found = need.length - need.filter(i => !photos[i]).length + (accidentNo && accident.length ? 1 : 0);
        if (missing.length) res.Problems.push(`Missing ${missing.length}: ${missing.join('; ')}`);
        Object.entries(photos).forEach(([item, files]) => { if (files.length > 1) res.Problems.push(copiesText(item, files)); });
        const known = new Set(need.concat(EXPECTED.stickers, accident));
        const stickers = EXPECTED.stickers.filter(i => photos[i]);
        if (stickers.length) res.Notes.push(`Sticker photos: ${stickers.join(', ')}`);
        const other = Object.keys(photos).filter(i => !known.has(i));
        if (other.length) res.Notes.push(`Other photos (defects or older wording): ${other.join('; ')}`);
        res.Notes.push(`${Object.values(photos).reduce((n, f) => n + f.length, 0)} files in all` +
          (frozen ? ', Frozen truck' : '') + `, ${tyres} tyres` + (accident.length ? `, ${accident.length} accident` : ''));
        if (new Date(c.Created) > oneHourAgo && res.Problems.length) res.Notes.push('Submitted in the last hour: photos may still be uploading from the phone.');
      } catch (e) { res.Problems.push(`Couldn't check: ${e.message}`); }
      results.push(res);
    });
  }

  // ---------------------------------------------------------------- report
  results.sort((a, b) => a.Kind.localeCompare(b.Kind) || b.ID - a.ID);
  const bad = results.filter(r => r.Problems.length);
  const show = SHOW_OK ? results : bad;
  console.log(`${results.length} checked: ${bad.length} with problems, ${results.length - bad.length} OK.`);
  if (show.length) {
    console.table(show.map(r => ({ Kind: r.Kind, ID: r.ID, Truck: r.Truck, Date: r.Date,
      'Photos found / expected': `${r.Found} / ${r.Expected}`, Problems: r.Problems.length })));
    show.forEach(r => {
      console.groupCollapsed(`${r.Kind} ${r.ID}, ${r.Truck}, ${r.Date}: ${r.Found} of ${r.Expected} photos` + (r.Problems.length ? `, ${r.Problems.length} problem(s)` : ', OK'));
      r.Problems.forEach(p => console.warn(p));
      r.Notes.forEach(n => console.log(n));
      console.groupEnd();
    });
    console.log('Click a ▶ line above to see its details.');
  }
  if (DOWNLOAD_CSV) {
    const q = v => `"${String(v ?? '').replace(/"/g, '""')}"`;
    const csv = ['Kind,ID,Truck,Date,Found,Expected,Problems,Notes']
      .concat(results.map(r => [r.Kind, r.ID, r.Truck, r.Date, r.Found, r.Expected, r.Problems.join(' | '), r.Notes.join(' | ')].map(q).join(',')))
      .join('\r\n');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob(['﻿' + csv], { type: 'text/csv' }));
    a.download = `Photo check ${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    console.log(`Saved ${a.download} to your Downloads folder.`);
  }
  console.log('=====');
})().catch(e => console.error('Photo check stopped:', e.message));
