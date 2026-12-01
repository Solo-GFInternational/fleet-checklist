"""
Recovers photos from failed SaveFleetPhotos runs (30 Nov 2026: runs started by a driver failed and
Power Automate only lets the person who started a run resubmit it).

Each failed run still holds the photo in its trigger outputs. For each failed run:
  1. Open the run -> click the trigger "When Power Apps calls a flow (V2)" -> Show raw outputs
     (if it offers a download link instead, download it).
  2. Copy everything and save it as a text file in files/miscellaneous/photo-recovery/ (any name, e.g. run1.json).
     One file per run.
Then, from the repo folder:
    py -3 -I scripts/recover_fleet_photos.py files/miscellaneous/photo-recovery
It writes, in that folder:
  - one image per run, named like FU806_Odometer_ck123_01.jpg (truck, photo type, checklist ID)
  - set_photo_properties.js: a browser-console script that tags the uploaded images in Fleet Photos
    with Truck No., Photo Type, Item, Record ID, Source List (and Run key / Stop key for invoices),
    exactly as SaveFleetPhotos would, so they show in the reviewer's Photos screen.
Upload the images to the Fleet Photos library (drag them onto its page), then run the .js in the
browser console on the Fleet Operations site (DRY_RUN first).

files/miscellaneous/photo-recovery/ is git-ignored: the photos can include a driver's licence.
"""
import base64
import json
import os
import re
import sys

JS = r'''/*
  Tags photos recovered from failed SaveFleetPhotos runs (made by scripts/recover_fleet_photos.py).
  Upload the images to the Fleet Photos library first. Then, on the Fleet Operations site, press F12,
  Console, paste this whole script, Enter. DRY_RUN = true only lists what it would set.
*/
(async () => {
  const DRY_RUN = true;
  const LIBRARY = 'Fleet Photos';
  const PHOTOS = @@META@@;

  const web = _spPageContextInfo.webAbsoluteUrl;
  const V = 'application/json;odata=verbose';
  const lib = `${web}/_api/web/lists/getbytitle('${encodeURIComponent(LIBRARY)}')`;
  const get = async u => { const r = await fetch(u, { headers: { Accept: V } }); return r.ok ? (await r.json()).d : null; };
  const root = (await get(`${lib}/RootFolder?$select=ServerRelativeUrl`))?.ServerRelativeUrl;
  if (!root) { console.log(`Library "${LIBRARY}" not found or no access`); return; }
  const digest = (await (await fetch(`${web}/_api/contextinfo`, { method: 'POST', headers: { Accept: V } })).json())
    .d.GetContextWebInformation.FormDigestValue;
  const out = [DRY_RUN ? 'DRY RUN (nothing changed)' : 'SETTING PROPERTIES'];
  let ok = 0, bad = 0;
  for (const p of PHOTOS) {
    const path = `${root}/${p.file}`.replace(/'/g, "''");
    const item = await get(`${web}/_api/web/GetFileByServerRelativeUrl('${encodeURIComponent(path)}')/ListItemAllFields?$select=Id`);
    if (!item) { out.push(`NOT FOUND  ${p.file}  (upload it to ${LIBRARY} first)`); bad++; continue; }
    const values = [
      ['TruckNo_x002e_', p.truck], ['PhotoType', p.type], ['Item', p.item],
      ['RecordID', String(p.recordId)], ['SourceList', p.source],
      ['RunKey', p.runKey || ''], ['StopKey', p.stopKey || ''],
    ].filter(([, v]) => v !== '' && v != null);
    if (DRY_RUN) { out.push(`would tag  ${p.file}  ->  ${values.map(v => v.join('=')).join('  ')}`); ok++; continue; }
    const r = await fetch(`${lib}/items(${item.Id})/validateUpdateListItem`, {
      method: 'POST', headers: { Accept: V, 'Content-Type': V, 'X-RequestDigest': digest },
      body: JSON.stringify({ formValues: values.map(([FieldName, FieldValue]) => ({ __metadata: { type: 'SP.ListItemFormUpdateValue' }, FieldName, FieldValue })), bNewDocumentUpdate: false }),
    });
    const res = r.ok ? (await r.json()).d.ValidateUpdateListItem.results : [];
    const errs = res.filter(x => x.HasException).map(x => `${x.FieldName}: ${x.ErrorMessage}`);
    if (r.ok && !errs.length) { out.push(`tagged     ${p.file}`); ok++; }
    else { out.push(`FAILED     ${p.file}  ${r.ok ? errs.join('; ') : r.status}`); bad++; }
  }
  out.push('', `${DRY_RUN ? 'would tag' : 'tagged'} ${ok}, problems ${bad}`);
  console.log('=====\n' + out.join('\n') + '\n=====');
})();
'''


def find_body(obj):
    """The trigger outputs as saved: {"body": {...}} or the body itself."""
    if isinstance(obj, dict) and 'body' in obj and isinstance(obj['body'], dict):
        return obj['body']
    return obj


def photo_bytes(f):
    if not isinstance(f, dict):
        return None
    data = f.get('contentBytes') or f.get('$content')
    if isinstance(data, dict):
        data = data.get('$content')
    if not isinstance(data, str):
        return None
    data = re.sub(r'^data:[^,]*,', '', data.strip())
    raw = base64.b64decode(data + '=' * (-len(data) % 4))
    # SaveFleetPhotos before the 29 Nov fix stored the base64 text; a nested layer decodes to text
    if raw[:4] not in (b'\xff\xd8\xff\xe0', b'\xff\xd8\xff\xe1', b'\x89PNG') and re.fullmatch(rb'[A-Za-z0-9+/=\s]+', raw[:200] or b'x'):
        try:
            raw = base64.b64decode(raw)
        except Exception:
            pass
    return raw


def slug(s):
    return re.sub(r'[^A-Za-z0-9]+', '', s or '')[:24] or 'x'


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    folder = sys.argv[1]
    meta, n = [], 0
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if not os.path.isfile(path) or name.lower().endswith(('.jpg', '.png', '.js')):
            continue
        try:
            body = find_body(json.loads(open(path, encoding='utf-8-sig').read()))
        except ValueError:
            print(f'skip {name}: not the raw outputs JSON (copy the whole "Show raw outputs" text)')
            continue
        raw = photo_bytes(body.get('file'))
        if not raw:
            print(f'skip {name}: no photo in it (is it the trigger\'s raw OUTPUTS?)')
            continue
        n += 1
        ext = '.png' if raw[:4] == b'\x89PNG' else '.jpg'
        truck, ptype, item = body.get('text', ''), body.get('text_1', ''), body.get('text_2', '')
        rec, source = body.get('number', 0), body.get('text_3', '')
        fname = f"{slug(truck)}_{slug(ptype)}_ck{rec}_recovered_{n:02d}{ext}"
        with open(os.path.join(folder, fname), 'wb') as fh:
            fh.write(raw)
        meta.append({'file': fname, 'truck': truck, 'type': ptype, 'item': item, 'recordId': rec,
                     'source': source, 'runKey': body.get('text_4', ''), 'stopKey': body.get('text_5', '')})
        print(f'{fname}  ({len(raw) // 1024} KB)  {ptype} / {item}')
    if not meta:
        raise SystemExit('no photos found')
    js = JS.replace('@@META@@', json.dumps(meta, ensure_ascii=False, indent=2))
    with open(os.path.join(folder, 'set_photo_properties.js'), 'w', encoding='utf-8') as fh:
        fh.write(js)
    print(f'\n{len(meta)} photos written to {folder}, plus set_photo_properties.js')
    print('Next: upload the images to Fleet Photos, then run set_photo_properties.js in the browser console.')


if __name__ == '__main__':
    main()
