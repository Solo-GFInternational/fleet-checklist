"""
Builds the "Fleet Checklist Submission" flow update: the email a signed-off checklist sends for entry
into MEX, with the checklist attached as a one-row spreadsheet (CSV).

It reads the package you exported from Power Automate (My flows -> ... -> Export -> Package (.zip))
and writes "Fleet Checklist Submission - fixed package.zip". Always export the live flow again just
before running it, so changes made in the designer since (e.g. the email's To/CC) are kept.

Layout (Krish Kumar's email, 1 Dec 2026). The CSV columns are scripts/checklist_export_columns.py,
the same list the Excel review template (files/workflows/Fleet Checklist review template.xlsx) is built from:
Checklist ID, Submitted, Truck number, Driver name, Site, then Defects count, Failed items,
Driver comments, Other comments (failed items first), then every other visible checklist item in
the app's order and wording, then the reviewer sign-off. Re-run it after any checklist change.
  - Yes/No and other Choice columns: the chosen value (field_N/Value)
  - text, number and km columns: the value
  - dates (date-only columns): dd/MM/yyyy as stored, no time-zone conversion
  - Defects count / Failed items: the items answered No (from Answers, the app's wording)
  - Driver comments: "<item>: <comment>" for each row of GF Fleet Checklist Defects for this
    checklist (ChecklistID = the checklist's ID), item named by checklist_items.json (fallback: Title)

Steps the package adds or changes (in run order):
  Get_defect_comments  SharePoint Get items, GF Fleet Checklist Defects, ChecklistID eq trigger ID
  Item_names           Compose: {internal field name: app wording}, from checklist_items.json
  Answers              Compose: every Yes/No item {Q wording, A answer, F field}
  No_Answers, No_item_names, Problems   (unchanged: the items answered No)
  Defect_list          Select: defect rows as {F field, N item name, C comment on one line}
  Comment_pairs        Select: "N: C" per defect row
  Driver_comments      Compose: Comment_pairs joined with "; "
  Failed_items         Compose: No_item_names joined with "; "
  Defects_count        Compose: number of items answered No
  Defect_lookup_json   Compose: Defect_list as {"r":{"d":[...]}} so a Select can find a comment
                       by field with xpath (a dummy row keeps it valid when there are none)
  Defect_rows          Select: one red table row (item, driver's comment) per item answered No
  Defects_html         Compose: "Defects: N" + the red table, or a green "No defects" line,
                       plus the driver's remarks when there are any
  Send_for_repairs_text  Compose: the Send For Repairs value, "Other: <details>" for Other (only for a choiceOther column; none since 16 Dec 2026)
  Checklist_row        Compose: the CSV row, columns as above
  Create_CSV_table     the attachment
  Excel_row            Compose: the same row as a {header: value} object, ready for a manual
                       Excel Online "Add a row into a table" step (PROJECT_HANDOVER.md 4.5d)
  Final_CSV, Send_an_email_(V2), Update_item
The email body gets Defects_html at the top (after the opening paragraph) in place of its old
"Items answered No" row, and its "Send for repairs" value comes from Send_for_repairs_text; To, CC,
Subject and the rest of the body are kept as exported.
No new connector is added (hand-made packages with new connectors were refused on import): the
.xlsx attachment with red cells is added by hand in the designer, see PROJECT_HANDOVER.md 4.5d.
Steps added by hand between Final_CSV and the email (that .xlsx part) are kept as exported, so the
flow can be exported and rebuilt again after it; any other unknown step stops the script.

Usage (from the repo folder):
    py -3 -I scripts/build_checklist_mex_flow.py <output folder> <exported package .zip>
e.g.
    py -3 -I scripts/build_checklist_mex_flow.py files/workflows "files/workflows/<checklist flow export>.zip"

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
sys.path.insert(0, HERE)
from checklist_export_columns import export_columns, load_items  # noqa: E402

FLOW_NAME = 'Fleet Checklist Submission'   # renamed from "Fleet Checklist to MEX" (user, 1 Dec 2026)
OUT_NAME = f'{FLOW_NAME} - fixed package.zip'
TZ = 'Fiji Standard Time'
DEFECTS_LIST = 'GF Fleet Checklist Defects'
CELL = 'border:1px solid #d0d8da; padding:6px 10px'
RED_ROW = 'background:#FADBD8; color:#9C0006'
NL_CR, NL_LF = "decodeUriComponent('%0D')", "decodeUriComponent('%0A')"


def value_expr(col, kind):
    t = f"triggerOutputs()?['body/{col}']"
    if kind in ('yesno', 'choice'):
        return f"@{{triggerOutputs()?['body/{col}/Value']}}"
    if kind == 'date':
        # date-only columns come back without a time zone ("2026-12-05T00:00:00.0000000"), which
        # convertFromUtc refuses; they need no conversion, so format them as they are (30 Nov 2026)
        return f"@{{if(empty({t}), '', formatDateTime({t}, 'dd/MM/yyyy'))}}"
    return f'@{{{t}}}'


def html_escape(x):
    """Power Automate expression that HTML-escapes the string expression x."""
    return f"replace(replace(replace({x}, '&', '&amp;'), '<', '&lt;'), '>', '&gt;')"


def compose(inputs, after):
    return {'type': 'Compose', 'inputs': inputs, 'runAfter': {after: ['Succeeded']} if after else {}}


def select(src, sel, after):
    return {'type': 'Select', 'inputs': {'from': src, 'select': sel}, 'runAfter': {after: ['Succeeded']}}


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    out_dir, src = sys.argv[1], sys.argv[2]
    items = load_items()
    cols = export_columns(items)

    zin = zipfile.ZipFile(src)
    files = {n: zin.read(n) for n in zin.namelist()}
    defs = [n for n in files if n.endswith('/definition.json')]
    if len(defs) != 1:
        raise SystemExit('expected one flow in the package')
    flow = json.loads(files[defs[0]].decode('utf-8-sig'))
    definition = flow['properties']['definition']
    old = definition['actions']
    trigger = next(iter(definition['triggers'].values()))
    dataset = trigger['inputs']['parameters']['dataset']  # the Fleet Operations site (not printed)
    old_row = old['Checklist_row']['inputs'][0]
    submitted = next((v for k, v in old_row.items() if k.strip().lower() == 'submitted'),
                     f"@{{convertFromUtc(triggerOutputs()?['body/Created'], '{TZ}', 'dd/MM/yyyy HH:mm')}}")
    for name in ('Create_CSV_table', 'No_Answers', 'No_item_names', 'Problems', 'Final_CSV',
                 'Send_an_email_(V2)', 'Update_item'):
        if name not in old:
            raise SystemExit(f'the exported flow has no {name} step')

    shown = sorted((i for i in items if not i.get('hidden') and i['kind'] != 'photoOnly'),
                   key=lambda i: i['order'])
    acts = {}
    # 1. driver comments: one GF Fleet Checklist Defects row per item answered No
    acts['Get_defect_comments'] = {
        'type': 'OpenApiConnection', 'runAfter': {},
        'inputs': {
            'parameters': {'dataset': dataset, 'table': DEFECTS_LIST,
                           '$filter': "ChecklistID eq @{triggerOutputs()?['body/ID']}", '$top': 500},
            'host': {'apiId': '/providers/Microsoft.PowerApps/apis/shared_sharepointonline',
                     'connectionName': 'shared_sharepointonline', 'operationId': 'GetItems'},
            'authentication': "@parameters('$authentication')"}}
    acts['Item_names'] = compose({i['field']: i['proposedName'] for i in items if i.get('proposedName')},
                                 'Get_defect_comments')
    # 2. the items answered No (Answers -> No_Answers -> No_item_names -> Problems, as before)
    acts['Answers'] = compose([{'Q': it['proposedName'], 'A': value_expr(it['field'], it['kind']),
                                'F': it['field']} for it in shown if it['kind'] == 'yesno'], 'Item_names')
    for name, after in (('No_Answers', 'Answers'), ('No_item_names', 'No_Answers'),
                        ('Problems', 'No_item_names')):
        acts[name] = dict(old[name], runAfter={after: ['Succeeded']})
    # 3. defect rows -> "Item: comment"
    comment = (f"replace(replace(coalesce(item()?['Comment'], ''), {NL_CR}, ''), {NL_LF}, ' ')")
    acts['Defect_list'] = select(
        "@body('Get_defect_comments')?['value']",
        {'F': "@coalesce(item()?['ItemField'], '')",
         'N': "@coalesce(outputs('Item_names')?[coalesce(item()?['ItemField'], '')], item()?['Title'], '')",
         'C': f'@trim({comment})'},
        'Problems')
    acts['Comment_pairs'] = select(
        "@body('Defect_list')",
        "@if(empty(item()?['C']), item()?['N'], concat(item()?['N'], ': ', item()?['C']))",
        'Defect_list')
    acts['Driver_comments'] = compose("@join(body('Comment_pairs'), '; ')", 'Comment_pairs')
    acts['Failed_items'] = compose("@join(body('No_item_names'), '; ')", 'Driver_comments')
    acts['Defects_count'] = compose("@length(body('No_Answers'))", 'Failed_items')
    # 4. email section: each item answered No with the driver's comment, in red
    acts['Defect_lookup_json'] = compose(
        "@concat('{\"r\":{\"d\":', string(union(createArray(json('{\"F\":\"_\",\"N\":\"\",\"C\":\"\"}')), "
        "body('Defect_list'))), '}}')", 'Defects_count')
    found = ("xpath(xml(json(outputs('Defect_lookup_json'))), "
             "concat('string(/r/d[F=\"', item()?['F'], '\"][1]/C)'))")
    q = html_escape("item()?['Q']")
    acts['Defect_rows'] = select(
        "@body('No_Answers')",
        f"@concat('<tr style=\"{RED_ROW}\"><td style=\"{CELL}\"><b>', {q}, "
        f"'</b></td><td style=\"{CELL}\">', if(empty({found}), '(no comment)', {html_escape(found)}), "
        "'</td></tr>')",
        'Defect_lookup_json')
    remarks = "triggerOutputs()?['body/field_51']"
    remarks_text = f"coalesce({remarks}, '')"
    acts['Defects_html'] = compose(
        "@concat(if(equals(length(body('No_Answers')), 0), "
        "'<p style=\"font-size:18px; color:#1e7b34; margin:12px 0\"><b>Defects: 0 - no defects</b></p>', "
        "concat('<p style=\"font-size:18px; color:#9C0006; margin:12px 0\"><b>Defects: ', "
        "string(length(body('No_Answers'))), '</b></p>', "
        "'<table style=\"border-collapse:collapse; font-size:14px; min-width:420px; margin-bottom:12px\">"
        f"<tbody><tr><th style=\"{CELL}; background:#9C0006; color:#ffffff; text-align:left\">Failed item</th>"
        f"<th style=\"{CELL}; background:#9C0006; color:#ffffff; text-align:left\">Driver comment</th></tr>', "
        "join(body('Defect_rows'), ''), '</tbody></table>')), "
        f"if(empty(trim(coalesce({remarks}, ''))), '', concat('<p style=\"margin:0 0 12px\"><b>Driver remarks:</b> ', "
        f"{html_escape(remarks_text)}, '</p>')))",
        'Defect_rows')
    # 5. the spreadsheet row, columns from checklist_export_columns.py
    computed = {'count': "@{outputs('Defects_count')}", 'failed': "@{outputs('Failed_items')}",
                'comments': "@{outputs('Driver_comments')}"}
    row, after = {}, 'Defects_html'
    for c in cols:
        if c['kind'] == 'choiceOther':   # Send For Repairs: "Other: <details>" (14 Dec 2026)
            v, o = f"triggerOutputs()?['body/{c['field']}/Value']", f"triggerOutputs()?['body/{c['other']}']"
            acts['Send_for_repairs_text'] = compose(
                f"@if(equals({v}, 'Other'), concat('Other: ', trim(coalesce({o}, ''))), coalesce({v}, ''))", after)
            after = 'Send_for_repairs_text'
    for c in cols:
        k = c['kind']
        row[c['header']] = (computed[k] if k in computed else submitted if k == 'created'
                            else "@{outputs('Send_for_repairs_text')}" if k == 'choiceOther'
                            else value_expr(c['field'], 'number' if k == 'id' else k))
    acts['Checklist_row'] = compose([row], after)
    acts['Create_CSV_table'] = dict(old['Create_CSV_table'], runAfter={'Checklist_row': ['Succeeded']})
    acts['Excel_row'] = compose("@first(outputs('Checklist_row'))", 'Create_CSV_table')
    acts['Final_CSV'] = dict(old['Final_CSV'], runAfter={'Excel_row': ['Succeeded']})
    # 6. email: the defects section at the top instead of the "Items answered No" row
    email = json.loads(json.dumps(old['Send_an_email_(V2)']))
    # steps added by hand between Final_CSV and the email (the .xlsx, PROJECT_HANDOVER.md 4.5d) are
    # kept as exported, with the email still after the last of them
    kept, cur = [], next(iter(email['runAfter']), None)
    while cur in old and cur != 'Final_CSV' and cur not in acts:
        kept.append(cur)
        cur = next(iter(old[cur]['runAfter']), None)
    if cur == 'Final_CSV' and kept:
        for name in reversed(kept):
            acts[name] = old[name]
    else:
        kept = []
        email['runAfter'] = {'Final_CSV': ['Succeeded']}
    p = email['inputs']['parameters']
    body = p['emailMessage/Body']
    if "outputs('Defects_html')" not in body:  # else: an export of an earlier build, already done
        body, n = re.subn(r'[ \t]*<tr>(?:(?!</tr>).)*Items answered No(?:(?!</tr>).)*</tr>\r?\n?', '',
                          body, flags=re.S)
        if n != 1:
            raise SystemExit('could not find the "Items answered No" row in the email body')
        body, n = re.subn(r'(\r?\n)(<table)', r"\1@{outputs('Defects_html')}\1\2", body, count=1)
        if n != 1:
            raise SystemExit('could not find the details table in the email body')
    # the body's "Send for repairs" row shows "Other: <details>" too (14 Dec 2026)
    if 'Send_for_repairs_text' in acts:
        body = body.replace("@{triggerOutputs()?['body/field_53/Value']}", "@{outputs('Send_for_repairs_text')}")
    p['emailMessage/Body'] = body
    acts['Send_an_email_(V2)'] = email
    acts['Update_item'] = old['Update_item']
    dropped = set(old) - set(acts) - {'Checklist_row', 'Answers'}
    if dropped:
        raise SystemExit(f'the exported flow has steps this script does not know: {sorted(dropped)}')
    definition['actions'] = acts

    # the flow's name (import with "Update" keeps the same flow and renames it)
    flow['properties']['displayName'] = FLOW_NAME
    manifest = json.loads(files['manifest.json'].decode('utf-8-sig'))
    manifest['details']['displayName'] = FLOW_NAME
    for v in manifest['resources'].values():
        if v.get('type') == 'Microsoft.Flow/flows':
            v['details']['displayName'] = FLOW_NAME
            v['suggestedCreationType'] = 'Update'
    files['manifest.json'] = json.dumps(manifest, ensure_ascii=False).encode('utf-8')
    files[defs[0]] = json.dumps(flow, ensure_ascii=False).encode('utf-8')
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, OUT_NAME)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for n_, data in files.items():
            z.writestr(n_, data)
    with open(out, 'wb') as fh:
        fh.write(buf.getvalue())
    print(f'wrote {out}')
    if kept:
        print(f'  kept the hand-added steps before the email: {", ".join(reversed(kept))}')
    print(f'  CSV columns: {len(row)} (scripts/checklist_export_columns.py); '
          f'Yes/No items for Defects: {len(acts["Answers"]["inputs"])}; steps: {len(acts)}')


if __name__ == '__main__':
    main()
