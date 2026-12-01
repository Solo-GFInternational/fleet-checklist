"""
Fixes the invoice photos in the "Run Sheet - Submission email" flow so they open (1 Dec 2026).

Cause: before 29 Nov 2026 SaveFleetPhotos saved each photo's base64 text as the file (Create file
had contentBytes instead of base64ToBinary(contentBytes)), so those files in Fleet Photos are text
with a .jpg name and the email attached them as they are. This package makes the email work for
both kinds of file:
  - Stored_text: the file read as text.
  - Photo_bytes: if that text is a photo in base64 ("/9j/" JPEG, "iVBOR" PNG, or a data:image URI),
    attach the decoded photo; otherwise the file is already a real image, attach it as it is.
  - attachment name ends .png for PNG photos, .jpg otherwise; the ~19 MB limit counts Photo_bytes.
  - ContentBytes is a file object {$content-type, $content}: as a plain "@{...}" string Outlook
    attached the base64 text itself, which is why the photos never opened.
Also: the "Wait for the run" loop checks every WAIT_MINUTES (1) and sends after MAX_CHECKS (15)
even if stops or photos are still missing (was every 2 min, 30 checks).
And from the release checklist (step 7):
  - Update item sets Title (Update item needs the required Title; without it the step could fail
    after the email had gone and send a false "failed" alert);
  - "Tell owner it failed" also runs when the Condition is skipped (an earlier step failed).

Usage (from the repo folder), with your latest export of the flow:
    py -3 -I scripts/fix_runsheet_email_photos.py files/workflows "files/<exported run sheet email flow>.zip"
Then: Power Automate -> Import -> Import Package (Legacy) -> the new zip -> flow: Update (your
existing Run Sheet - Submission email) -> pick your SharePoint and Outlook connections -> Import ->
turn the flow back on (an import turns it off).
Export the flow again first if you changed it since the export (recipients etc.): the import
replaces the whole flow with what is in the package. Packages contain site addresses and emails:
keep them out of git (files/.gitignore ignores *.zip).
"""
import io
import json
import os
import sys
import zipfile

OUT_NAME = 'Run Sheet - Submission email - fixed package.zip'
WAIT_MINUTES = 1   # how often it checks whether the whole run has arrived
MAX_CHECKS = 15    # then it sends with whatever is there (user's choice, 1 Dec 2026)


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    out_dir, src = sys.argv[1], sys.argv[2]
    zin = zipfile.ZipFile(src)
    files = {n: zin.read(n) for n in zin.namelist()}
    dpath = next(n for n in files if n.endswith('/definition.json'))
    flow = json.loads(files[dpath].decode('utf-8-sig'))
    acts = flow['properties']['definition']['actions']
    cond = acts['Condition']['actions']
    loop = cond['For_each_invoice']['actions']
    if 'Photo_bytes' in loop:
        raise SystemExit('this export already has the fix')

    raw = "body('Get_invoice_content')?['$content']"
    txt = "outputs('Stored_text')"
    loop['Stored_text'] = {'type': 'Compose', 'runAfter': {'Get_invoice_content': ['Succeeded']},
                           'inputs': f"@base64ToString({raw})"}
    loop['Photo_bytes'] = {'type': 'Compose', 'runAfter': {'Stored_text': ['Succeeded']}, 'inputs': (
        f"@if(startsWith({txt}, 'data:image'), last(split({txt}, ',')), "
        f"if(or(startsWith(trim({txt}), '/9j/'), startsWith(trim({txt}), 'iVBOR')), trim({txt}), {raw}))")}
    fits = loop['Fits_in_email']
    fits['runAfter'] = {'Photo_bytes': ['Succeeded']}
    size = "length(string(outputs('Photo_bytes')))"
    fits['expression'] = {'and': [{'less': [f"@add(variables('photoChars'), {size})",
                                            fits['expression']['and'][0]['less'][1]]}]}
    fa = fits['actions']
    fa['Count_photo_size']['inputs']['value'] = f'@{size}'
    val = fa['Add_photo_file']['inputs']['value']
    name = val['Name']
    assert name.endswith("'.jpg')}"), name
    val['Name'] = name[:-len("'.jpg')}")] + "if(startsWith(string(outputs('Photo_bytes')), 'iVBOR'), '.png', '.jpg'))}"
    # Outlook's ContentBytes must be a file object, not a string: given "@{...}" text it attached
    # the base64 text itself, so every photo arrived as unopenable text (seen 1 Dec 2026)
    val['ContentBytes'] = {
        '$content-type': "@{if(startsWith(string(outputs('Photo_bytes')), 'iVBOR'), 'image/png', 'image/jpeg')}",
        '$content': "@{outputs('Photo_bytes')}",
    }

    # wait for the run: check every WAIT_MINUTES, give up after MAX_CHECKS and send what is there
    wait = acts['Wait_for_the_run']
    wait['actions']['Wait_a_minute']['inputs']['interval'] = {'count': WAIT_MINUTES, 'unit': 'Minute'}
    wait['limit'] = {'count': MAX_CHECKS + 5, 'timeout': f'PT{MAX_CHECKS * WAIT_MINUTES * 2}M'}
    expr = wait['expression']
    assert "variables('tries'), 30)" in expr, expr
    wait['expression'] = expr.replace("variables('tries'), 30)", f"variables('tries'), {MAX_CHECKS})")

    upd = cond['Update_item']['inputs']['parameters']
    upd.setdefault('item/Title', "@triggerBody()?['Title']")
    tell = acts.get('Tell_owner_it_failed')
    if tell:
        ra = tell['runAfter'].setdefault('Condition', [])
        for s in ('Failed', 'TimedOut', 'Skipped'):
            if s not in ra:
                ra.append(s)

    manifest = json.loads(files['manifest.json'].decode('utf-8-sig'))
    for v in manifest['resources'].values():
        if v.get('type') == 'Microsoft.Flow/flows':
            v['suggestedCreationType'] = 'Update'
    files[dpath] = json.dumps(flow, ensure_ascii=False).encode('utf-8')
    files['manifest.json'] = json.dumps(manifest, ensure_ascii=False).encode('utf-8')
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, OUT_NAME)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, data in files.items():
            z.writestr(n, data)
    with open(out, 'wb') as fh:
        fh.write(buf.getvalue())
    print(f'wrote {out}')
    print('  invoice photos: decoded when stored as base64 text; Update item sets Title; '
          'failure alert also on skipped')
    print(f'  waits for the run: every {WAIT_MINUTES} min, up to {MAX_CHECKS} checks, then sends')


if __name__ == '__main__':
    main()
