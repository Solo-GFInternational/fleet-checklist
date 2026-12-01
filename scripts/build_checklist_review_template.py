"""Build the Fleet Checklist review spreadsheet template (the MEX email attachment).

Power Automate copies this file for each signed-off fleet checklist, appends one row with the
Excel Online (Business) action "Add a row into a table" (table tblChecklist) and emails the copy.

    py -3 -I scripts/build_checklist_review_template.py files
    -> files/workflows/Fleet Checklist review template.xlsx

Columns come from scripts/checklist_export_columns.py (export_columns()), in that order, so the
template always matches the flow builder. Standard library only (writes the .xlsx XML directly).

Layout (logistics manager's request): failed items first, prominent driver comments, a defects
count, failed items in red.
  - Sheet "Checklist", row 1 = headers (bold white on teal 089090, wrapped). Header row and the
    first 9 columns (through "Other comments") are frozen.
  - Table tblChecklist (xl/tables/table1.xml). THE NAME MUST NOT CHANGE: the flow refers to it.
  - Conditional formatting on the table's first body row (row 2) only. Excel grows these ranges
    with the table as rows are added (checked through COM: J2:L2 became J2:L4 after 3 adds).
    Ranges that run further down (J2:J5000, whole columns) do NOT work: each added row is
    inserted above them, so they slide down and the data rows end up unformatted. Each copy of
    the template holds one checklist, in row 2, so even if Excel Online did not grow the
    ranges, the row that matters is formatted:
      Yes/No item columns: cell = "No"            -> light red fill, dark red bold text
      Defects count:       > 0 (number or text)   -> white bold text on red
      Failed items, Driver comments: not blank    -> light red fill, dark red text (both columns
                                                     also wrap text, via the table column format)

The empty data row: an OOXML table needs at least one data row, so ref is A1:<last>2 with the
table attribute insertRow="1" and no row 2 in the sheet data. Those are the same table settings
desktop Excel saves for a table made from a header row alone: the table has 0 data rows, row 2
is only Excel's "insert row" placeholder, and the first added row goes into row 2, not below a
blank row. Checked through Excel COM when this script was written (ListRows.Count = 0 on open;
ListRows.Add filled row 2, then row 3). Excel Online's "Add a row into a table" uses the same
table model, but that was not tested; if it ever left row 2 blank, the only effect would be one
empty row above the data.

Why the header colour is a custom table style ("GF Checklist") and not cell formatting: Excel
copies the row above's cell formatting into an added row, and in an empty table the row above is
the header, so teal header cells gave every new row a teal fill with white text. A table style is
drawn by the table itself and never copied into data rows.
"""
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from checklist_export_columns import export_columns  # noqa: E402

FILE_NAME = 'Fleet Checklist review template.xlsx'
SHEET = 'Checklist'
TABLE = 'tblChecklist'
FROZEN_COLS = 9          # Checklist ID .. Other comments

# column width by kind; long item names get more room so the header wraps to ~3 lines
WIDTH = {'id': 11, 'created': 18, 'text': 18, 'count': 10, 'failed': 45, 'comments': 55,
         'number': 14, 'km': 14, 'date': 14, 'choice': 16, 'yesno': 16}
WIDE_TEXT = {'failed', 'comments'}


def _esc(s):
    return (str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            .replace('"', '&quot;').replace("'", '&apos;'))


def _col(i):
    """0-based column index -> letters (0 -> A)."""
    s = ''
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def _width(c):
    w = WIDTH.get(c['kind'], 16)
    if c['kind'] == 'yesno' and len(c['header']) > 36:
        w = 20
    if c['header'] == 'Other comments':
        w = 30
    return w


# cellXfs: 0 default, 1 header cell (wrap only: added rows copy it), 2 wrapped data column
# dxfs:    0 "No" item, 1 defects > 0, 2 failed items / comments not blank, 3 wrap (table column data),
#          4 table body borders, 5 table header (bold white on teal), 6 row stripe
LINE = '<color rgb="FFD0D8DA"/>'
BORDERS = ''.join(f'<{e} style="thin">{LINE}</{e}>' for e in ('left', 'right', 'top', 'bottom'))
STYLES = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<fonts count="1"><font><sz val="10"/><name val="Arial"/></font></fonts>
<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>
<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="3">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
</cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
<dxfs count="7">
<dxf><font><b/><color rgb="FF9C0006"/></font><fill><patternFill patternType="solid"><bgColor rgb="FFFFC7CE"/></patternFill></fill></dxf>
<dxf><font><b/><color rgb="FFFFFFFF"/></font><fill><patternFill patternType="solid"><bgColor rgb="FFC4314B"/></patternFill></fill></dxf>
<dxf><font><color rgb="FF9C0006"/></font><fill><patternFill patternType="solid"><bgColor rgb="FFFADBD8"/></patternFill></fill></dxf>
<dxf><alignment vertical="top" wrapText="1"/></dxf>
<dxf><border>{BORDERS}<vertical style="thin">{LINE}</vertical><horizontal style="thin">{LINE}</horizontal></border></dxf>
<dxf><font><b/><color rgb="FFFFFFFF"/></font><fill><patternFill patternType="solid"><bgColor rgb="FF089090"/></patternFill></fill></dxf>
<dxf><fill><patternFill patternType="solid"><bgColor rgb="FFF3F6F6"/></patternFill></fill></dxf>
</dxfs>
<tableStyles count="1" defaultTableStyle="TableStyleMedium2" defaultPivotStyle="PivotStyleLight16">
<tableStyle name="GF Checklist" pivot="0" count="3">
<tableStyleElement type="wholeTable" dxfId="4"/><tableStyleElement type="headerRow" dxfId="5"/><tableStyleElement type="firstRowStripe" dxfId="6"/>
</tableStyle></tableStyles>
</styleSheet>'''


def _ranges(idx):
    """Column indexes -> space-separated sqref of row-2 blocks (e.g. "J2:L2 N2:AB2")."""
    out, start = [], None
    idx = sorted(idx)
    for n, i in enumerate(idx):
        if start is None:
            start = i
        if n + 1 == len(idx) or idx[n + 1] != i + 1:
            out.append(f'{_col(start)}2:{_col(i)}2')
            start = None
    return ' '.join(out)


def build(outdir):
    cols = export_columns()
    headers = [c['header'] for c in cols]
    n = len(cols)
    last = _col(n - 1)
    kinds = [c['kind'] for c in cols]

    # sheet data: the header row only (row 2 is the table's insert row, which Excel leaves out too)
    hdr = ''.join(f'<c r="{_col(i)}1" s="1" t="inlineStr"><is><t xml:space="preserve">{_esc(h)}</t></is></c>'
                  for i, h in enumerate(headers))
    rows = f'<row r="1" ht="54" customHeight="1">{hdr}</row>'
    wrap_col = ' style="2"'
    col_xml = ''.join(f'<col min="{i + 1}" max="{i + 1}" width="{_width(c)}" customWidth="1"'
                      f'{wrap_col if c["kind"] in WIDE_TEXT else ""}/>' for i, c in enumerate(cols))

    yesno = [i for i, k in enumerate(kinds) if k == 'yesno']
    count_c = _col(kinds.index('count'))
    failed_c, comments_c = _col(kinds.index('failed')), _col(kinds.index('comments'))
    cf = [
        (_ranges(yesno),
         '<cfRule type="cellIs" dxfId="0" priority="1" operator="equal"><formula>"No"</formula></cfRule>'),
        # IFERROR(--x) so a count the flow writes as text ("2") still works; blank and "0" stay plain
        (f'{count_c}2',
         f'<cfRule type="expression" dxfId="1" priority="2"><formula>IFERROR(--{count_c}2,0)&gt;0</formula></cfRule>'),
        # one rule per column: an expression is relative to the top-left cell of its range
        (f'{failed_c}2',
         f'<cfRule type="expression" dxfId="2" priority="3"><formula>LEN(TRIM({failed_c}2))&gt;0</formula></cfRule>'),
        (f'{comments_c}2',
         f'<cfRule type="expression" dxfId="2" priority="4"><formula>LEN(TRIM({comments_c}2))&gt;0</formula></cfRule>'),
    ]
    cf_xml = ''.join(f'<conditionalFormatting sqref="{r}">{rule}</conditionalFormatting>' for r, rule in cf)

    fc = _col(FROZEN_COLS)
    view = ('<sheetViews><sheetView tabSelected="1" workbookViewId="0">'
            f'<pane xSplit="{FROZEN_COLS}" ySplit="1" topLeftCell="{fc}2" activePane="bottomRight" state="frozen"/>'
            f'<selection pane="topRight" activeCell="{fc}1" sqref="{fc}1"/>'
            '<selection pane="bottomLeft" activeCell="A2" sqref="A2"/>'
            f'<selection pane="bottomRight" activeCell="{fc}2" sqref="{fc}2"/>'
            '</sheetView></sheetViews>')
    sheet = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
             '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
             'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
             f'<dimension ref="A1:{last}1"/>{view}<sheetFormatPr defaultRowHeight="15"/>'
             f'<cols>{col_xml}</cols><sheetData>{rows}</sheetData>{cf_xml}'
             '<pageMargins left="0.5" right="0.5" top="0.75" bottom="0.75" header="0.3" footer="0.3"/>'
             '<pageSetup orientation="landscape" fitToHeight="0"/>'
             '<tableParts count="1"><tablePart r:id="rId1"/></tableParts></worksheet>')

    wrap_dxf = ' dataDxfId="3"'
    tcols = ''.join(f'<tableColumn id="{i + 1}" name="{_esc(h)}"'
                    f'{wrap_dxf if kinds[i] in WIDE_TEXT else ""}/>' for i, h in enumerate(headers))
    table = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
             '<table xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
             f'id="1" name="{TABLE}" displayName="{TABLE}" ref="A1:{last}2" insertRow="1" totalsRowShown="0">'
             f'<autoFilter ref="A1:{last}2"/>'
             f'<tableColumns count="{n}">{tcols}</tableColumns>'
             '<tableStyleInfo name="GF Checklist" showFirstColumn="0" showLastColumn="0" '
             'showRowStripes="1" showColumnStripes="0"/></table>')

    rel = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    ct = 'application/vnd.openxmlformats-officedocument'
    files = {
        '[Content_Types].xml': '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            f'<Override PartName="/xl/workbook.xml" ContentType="{ct}.spreadsheetml.sheet.main+xml"/>'
            f'<Override PartName="/xl/worksheets/sheet1.xml" ContentType="{ct}.spreadsheetml.worksheet+xml"/>'
            f'<Override PartName="/xl/tables/table1.xml" ContentType="{ct}.spreadsheetml.table+xml"/>'
            f'<Override PartName="/xl/styles.xml" ContentType="{ct}.spreadsheetml.styles+xml"/>'
            '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
            f'<Override PartName="/docProps/app.xml" ContentType="{ct}.extended-properties+xml"/>'
            '</Types>',
        '_rels/.rels': '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{rel}/officeDocument" Target="xl/workbook.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
            f'<Relationship Id="rId3" Type="{rel}/extended-properties" Target="docProps/app.xml"/>'
            '</Relationships>',
        'docProps/core.xml': '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Fleet Checklist review</dc:title></cp:coreProperties>',
        'docProps/app.xml': '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
            '<Application>Microsoft Excel</Application></Properties>',
        'xl/workbook.xml': '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            f'xmlns:r="{rel}"><bookViews><workbookView activeTab="0"/></bookViews><sheets>'
            f'<sheet name="{SHEET}" sheetId="1" r:id="rId1"/></sheets></workbook>',
        'xl/_rels/workbook.xml.rels': '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{rel}/worksheet" Target="worksheets/sheet1.xml"/>'
            f'<Relationship Id="rId2" Type="{rel}/styles" Target="styles.xml"/></Relationships>',
        'xl/worksheets/_rels/sheet1.xml.rels': '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{rel}/table" Target="../tables/table1.xml"/></Relationships>',
        'xl/worksheets/sheet1.xml': sheet,
        'xl/tables/table1.xml': table,
        'xl/styles.xml': STYLES,
    }
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, FILE_NAME)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    print(f'wrote {path} ({n} columns, table {TABLE} A1:{last}2)')
    for r, rule in cf:
        print('  CF', r.split(' ')[0] + (' ...' if ' ' in r else ''), '<-', rule.split('dxfId')[0].strip())
    return path


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    build(sys.argv[1])
