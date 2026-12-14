"""
The columns of the Fleet Checklist review spreadsheet (the MEX email attachment), in order.
One source for both the Excel template (scripts/build_checklist_review_template.py) and the flow
builder (scripts/build_checklist_mex_flow.py), so their column headers always match.

Layout (Krish Kumar's email, 1 Dec 2026): one row per checklist.
  1. Checklist ID, Submitted, Truck number, Driver name, Site
  2. Defects count, Failed items, Driver comments, Other comments   <- failed items first
  3. every other visible checklist item, in the app's order and wording (proposedName)
  4. reviewer sign-off: Approval For Delivery, Send For Repairs, Date Of Declaration, Manager Name
"Failed items" lists the items answered No; "Driver comments" lists "Item: comment" for each No
(from the GF Fleet Checklist Defects list). Cells answered No are shown red by the template.

Each column is a dict: header, kind, field (SharePoint internal name, or None for a computed
column). kind: id, created, text, number, km, date, yesno, choice, choiceOther, count, failed, comments.
choiceOther: a Choice column whose "Other" carries details in the text column named by 'other'.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
HEADER_FIELDS = ('field_1', 'field_2', 'field_3')       # Truck number, Driver name, Site
OTHER_COMMENTS = 'field_51'
SIGNOFF = [
    {'header': 'Approval For Delivery', 'kind': 'choice', 'field': 'field_52'},
    # "Other" (14 Dec 2026) is shown with its details: "Other: <SendForRepairsOther>"
    {'header': 'Send For Repairs', 'kind': 'choiceOther', 'field': 'field_53', 'other': 'SendForRepairsOther'},
    {'header': 'Date Of Declaration', 'kind': 'date', 'field': 'field_55'},
    {'header': 'Manager Name', 'kind': 'text', 'field': 'field_54'},
]


def load_items(path=None):
    return json.load(open(path or os.path.join(HERE, 'checklist_items.json'), encoding='utf-8'))['items']


def shown_items(items):
    """Visible items with a value, in the app's order (photo-only items have no column)."""
    return sorted((i for i in items if not i.get('hidden') and i['kind'] != 'photoOnly'),
                  key=lambda i: i['order'])


def export_columns(items=None):
    items = shown_items(items or load_items())
    by_field = {i['field']: i for i in items}
    cols = [{'header': 'Checklist ID', 'kind': 'id', 'field': 'ID'},
            {'header': 'Submitted', 'kind': 'created', 'field': 'Created'}]
    for f in HEADER_FIELDS:
        it = by_field[f]
        cols.append({'header': it['proposedName'], 'kind': it['kind'], 'field': f})
    cols += [{'header': 'Defects count', 'kind': 'count', 'field': None},
             {'header': 'Failed items', 'kind': 'failed', 'field': None},
             {'header': 'Driver comments', 'kind': 'comments', 'field': None}]
    oc = by_field[OTHER_COMMENTS]
    cols.append({'header': oc['proposedName'], 'kind': oc['kind'], 'field': OTHER_COMMENTS})
    for it in items:
        if it['field'] in HEADER_FIELDS or it['field'] == OTHER_COMMENTS:
            continue
        cols.append({'header': it['proposedName'], 'kind': it['kind'], 'field': it['field']})
    cols += SIGNOFF
    headers = [c['header'] for c in cols]
    assert len(headers) == len(set(headers)), 'duplicate column header'
    return cols


if __name__ == '__main__':
    for n, c in enumerate(export_columns(), 1):
        print(f"{n:>3}  {c['kind']:<9} {c['field'] or '-':<20} {c['header']}")
