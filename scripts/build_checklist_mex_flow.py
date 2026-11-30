"""
Fixes the "Fleet Checklist to MEX" flow: its CSV row (Checklist_row) and the answer list behind the
"Problems" line (Answers) were saved with every value empty, so the emailed spreadsheet only showed
Submitted (found 29 Nov 2026). This fills each CSV column with the matching Fleet Checklist value.

It reads the package you exported from Power Automate (My flows -> ... -> Export -> Package (.zip))
and writes "Fleet Checklist to MEX - fixed package.zip" with only those two steps changed.
Since 30 Nov 2026 the CSV columns are the checklist as the app shows it, built from
scripts/checklist_items.json: Checklist ID, Submitted, then every visible item in the app's order
with its wording (proposedName = the SharePoint display name), then the reviewer sign-off columns.
Hidden, removed and photo-only items are left out. Re-run it after any checklist change.
  - Yes/No and other Choice columns: the chosen value (field_N/Value)
  - text and number columns (including the blower service km): the value
  - dates (date-only columns): dd/MM/yyyy as stored, no time-zone conversion
Comments per section are empty since 23 Nov 2026: comments on a No are rows in the
GF Fleet Checklist Defects list, and the email's "Problems" line lists the items answered No.

Usage (from the repo folder):
    py -3 -I scripts/build_checklist_mex_flow.py <output folder> <exported package .zip>
e.g.
    py -3 -I scripts/build_checklist_mex_flow.py files "files/FleetChecklist_20261129085821.zip"

Then in Power Automate: My flows -> Import -> Import Package (Legacy) -> upload the new .zip ->
for the flow choose "Update" (keeps the same flow) -> pick your SharePoint and Office 365 Outlook
connections -> Import. The packages contain your site address, list IDs and email address: keep them
out of git (files/.gitignore ignores *.zip).
"""
import io
import json
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_NAME = 'Fleet Checklist to MEX - fixed package.zip'
TZ = 'Fiji Standard Time'
SIGNOFF = {  # reviewer sign-off, last in the CSV as on the checklist's last page
    'Approval For Delivery': "@{triggerOutputs()?['body/field_52/Value']}",
    'Send For Repairs': "@{triggerOutputs()?['body/field_53/Value']}",
    'Date Of Declaration': "@{if(empty(triggerOutputs()?['body/field_55']), '', formatDateTime(triggerOutputs()?['body/field_55'], 'dd/MM/yyyy'))}",
    'Manager Name': "@{triggerOutputs()?['body/field_54']}",
}
DELETED = {'field_8', 'field_12', 'field_20', 'field_38', 'field_41', 'field_42', 'field_45',
           'field_47', 'field_48', 'CabGlassPassenger'}
# headers that aren't checklist items: (column, kind)
EXTRA = {
    'checklist id': ('ID', 'number'),
    'approval for delivery': ('field_52', 'choice'),
    'send for repairs': ('field_53', 'choice'),
    'manager name': ('field_54', 'text'),
    'date of declaration': ('field_55', 'date'),
    # blower service is due at a km reading since 30 Nov 2026: the old date header carries the km
    'blower service due date': ('AccBlowerServiceKm', 'number'),
}


def norm(s):
    return re.sub(r'\s+', ' ', re.sub('[–—-]', '-', s or '')).strip().lower()


def value_expr(col, kind):
    t = f"triggerOutputs()?['body/{col}']"
    if kind in ('yesno', 'choice'):
        return f"@{{triggerOutputs()?['body/{col}/Value']}}"
    if kind == 'date':
        # date-only columns come back without a time zone ("2026-12-05T00:00:00.0000000"), which
        # convertFromUtc refuses; they need no conversion, so format them as they are (30 Nov 2026)
        return f"@{{if(empty({t}), '', formatDateTime({t}, 'dd/MM/yyyy'))}}"
    return f'@{{{t}}}'


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    out_dir, src = sys.argv[1], sys.argv[2]
    items = json.load(open(os.path.join(HERE, 'checklist_items.json'), encoding='utf-8'))['items']
    by_name = {}
    for it in items:
        for k in (it.get('currentName'), it.get('proposedName')):
            if k:
                by_name[norm(k)] = (it['field'], it['kind'])
    by_name.update(EXTRA)  # EXTRA wins over the checklist items (e.g. blower km)

    zin = zipfile.ZipFile(src)
    files = {n: zin.read(n) for n in zin.namelist()}
    defs = [n for n in files if n.endswith('/definition.json')]
    if len(defs) != 1:
        raise SystemExit('expected one flow in the package')
    flow = json.loads(files[defs[0]].decode('utf-8-sig'))
    acts = flow['properties']['definition']['actions']
    old_row = acts['Checklist_row']['inputs'][0]
    submitted = next((v for k, v in old_row.items() if norm(k) == 'submitted'), '')

    # The CSV follows the checklist as the app shows it (30 Nov 2026): same items, same order, same
    # wording (proposedName = the SharePoint display name the app shows). Hidden, removed and
    # photo-only items are left out; the reviewer sign-off columns go last.
    shown = sorted((i for i in items if not i.get('hidden') and i['kind'] != 'photoOnly'),
                   key=lambda i: i['order'])
    row = {'Checklist ID': value_expr('ID', 'number'), 'Submitted': submitted}
    for it in shown:
        row[it['proposedName']] = value_expr(it['field'], it['kind'])
    row.update(SIGNOFF)
    acts['Checklist_row']['inputs'] = [row]
    # the "Problems" line: every Yes/No item, so the ones answered No can be listed
    acts['Answers']['inputs'] = [{'Q': it['proposedName'], 'A': value_expr(it['field'], it['kind'])}
                                 for it in shown if it['kind'] == 'yesno']
    filled, answers = len(row), acts['Answers']['inputs']

    files[defs[0]] = json.dumps(flow, ensure_ascii=False).encode('utf-8')
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, OUT_NAME)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, data in files.items():
            z.writestr(n, data)
    with open(out, 'wb') as fh:
        fh.write(buf.getvalue())
    print(f'wrote {out}')
    print(f'  CSV columns: {filled} (checklist order and wording); Yes/No items for Problems: {len(answers)}')


if __name__ == '__main__':
    main()
