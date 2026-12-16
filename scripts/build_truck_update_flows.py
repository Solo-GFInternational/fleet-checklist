"""
NOT WORKING (29 Nov 2026): both packages this builds were refused by Import Package (Legacy), from
scratch and from a copied export. Build the flows by hand instead (PROJECT_HANDOVER.md 4.5b). Kept
in case the cause is found.

Builds import packages for the two "UpdateTruckFromSubmissions" flows (PROJECT_HANDOVER.md 4.5b),
so they don't have to be built by hand:
  - "UpdateTruckFromSubmissions - Checklist": when a Fleet Checklist row is created, the truck's
    LastOdometer / LastOdometerDate (from the Odometer reading, field_50) and COF expiry, Blower
    service due, Truck service due (from AccCOFExpiry, AccBlowerServiceDue, AccTruckServiceDue)
  - "UpdateTruckFromSubmissions - Run sheet": when a Run Sheets row is created, LastOdometer /
    LastOdometerDate from EndMileage.
A lower odometer never replaces a higher one, and a due date only moves later. Both use only the
SharePoint connection. Run scripts/create_trucks_list.js first (adds the odometer columns).

It takes the site address and the SharePoint connection from a flow package you already exported
(any flow on the Fleet Operations site that uses SharePoint, e.g. Fleet Checklist to MEX), and the
Run Sheets list ID from the Run Sheet submission email export. Fleet Checklist's list ID comes from
the first package when its trigger is on Fleet Checklist; GF Fleet Trucks is named by its title.

Usage (from the repo folder):
    py -3 -I scripts/build_truck_update_flows.py <output folder> <Fleet Checklist flow .zip> <Run Sheets flow .zip>
e.g.
    py -3 -I scripts/build_truck_update_flows.py files/workflows "files/workflows/<checklist flow export>.zip" "files/workflows/<run sheet email export>.zip"

Then for each new package: Power Automate -> My flows -> Import -> Import Package (Legacy) ->
upload -> "Create as new" -> pick your SharePoint (and, if listed, Outlook) connection -> Import
-> open the flow -> Turn on.
The flow's owner needs edit rights on GF Fleet Trucks. The packages contain your site address and
list IDs: keep them out of git (files/.gitignore ignores *.zip).
"""
import io
import json
import os
import sys
import zipfile

TRUCKS = 'GF Fleet Trucks'
SP_API = '/providers/Microsoft.PowerApps/apis/shared_sharepointonline'


def read_pkg(path):
    z = zipfile.ZipFile(path)
    files = {n: z.read(n) for n in z.namelist()}
    d = [n for n in files if n.endswith('/definition.json')]
    if len(d) != 1:
        raise SystemExit(f'{path}: expected one flow in the package')
    flow = json.loads(files[d[0]].decode('utf-8-sig'))
    manifest = json.loads(files['manifest.json'].decode('utf-8-sig'))
    return flow, manifest


def trigger_params(flow):
    t = next(iter(flow['properties']['definition']['triggers'].values()))
    return t['inputs']['parameters']


def sp(op, params, after=None):
    return {'type': 'OpenApiConnection', 'runAfter': after or {},
            'inputs': {'parameters': params,
                       'host': {'apiId': SP_API, 'connectionName': 'shared_sharepointonline', 'operationId': op},
                       'authentication': "@parameters('$authentication')"}}


def odo_exprs(src):
    new = f"triggerOutputs()?['body/{src}']"
    higher = (f"greater(float(coalesce({new}, 0)), float(coalesce(outputs('Truck')?['LastOdometer'], 0)))")
    return {'item/LastOdometer': f"@if({higher}, {new}, outputs('Truck')?['LastOdometer'])",
            'item/LastOdometerDate': f"@if({higher}, triggerOutputs()?['body/Created'], outputs('Truck')?['LastOdometerDate'])"}


def later_date(src, dst):
    new, old = f"triggerOutputs()?['body/{src}']", f"outputs('Truck')?['{dst}']"
    return (f"@if(and(not(empty({new})), or(empty({old}), greater(ticks({new}), ticks({old})))), {new}, {old})")


def definition(site, list_id, truck_field, update_fields):
    after = lambda n: {n: ['Succeeded']}
    update = {'dataset': site, 'table': TRUCKS, 'id': "@outputs('Truck')?['ID']",
              'item/Title': "@outputs('Truck')?['Title']"}
    update.update(update_fields)
    return {
        '$schema': 'https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#',
        'contentVersion': '1.0.0.0',
        'parameters': {'$authentication': {'defaultValue': {}, 'type': 'SecureObject'},
                       '$connections': {'defaultValue': {}, 'type': 'Object'}},
        'triggers': {'When_an_item_is_created': {
            'recurrence': {'frequency': 'Minute', 'interval': 1},
            'splitOn': "@triggerOutputs()?['body/value']",
            'type': 'OpenApiConnection',
            'inputs': {'parameters': {'dataset': site, 'table': list_id},
                       'host': {'apiId': SP_API, 'connectionName': 'shared_sharepointonline',
                                'operationId': 'GetOnNewItems'},
                       'authentication': "@parameters('$authentication')"}}},
        'actions': {
            'Get_truck': sp('GetItems', {'dataset': site, 'table': TRUCKS,
                                         '$filter': f"Title eq '@{{triggerOutputs()?['body/{truck_field}']}}'",
                                         '$top': 1}),
            'Truck_found': {
                'type': 'If', 'runAfter': after('Get_truck'),
                'expression': {'and': [{'greater': ["@length(outputs('Get_truck')?['body/value'])", 0]}]},
                'actions': {
                    'Truck': {'type': 'Compose', 'runAfter': {},
                              'inputs': "@first(outputs('Get_truck')?['body/value'])"},
                    'Update_truck': sp('PatchItem', update, after('Truck')),
                },
                'else': {'actions': {}}},
        },
        'outputs': {},
    }


def package(out_dir, name, defn, template_zip):
    """Copy the exported template package and swap in the new flow, the way the run sheet email
    package is built (a package made from scratch was refused on import, 29 Nov 2026). The template's
    metadata, resource IDs and connections are kept; the Outlook connection, if any, is just unused."""
    z = zipfile.ZipFile(template_zip)
    files = {n: z.read(n) for n in z.namelist()}
    dpath = next(n for n in files if n.endswith('/definition.json'))
    flow = json.loads(files[dpath].decode('utf-8-sig'))
    old = flow['properties']['definition']
    defn = dict(defn)
    if 'metadata' in old:
        defn = {'metadata': old['metadata'], **defn}
    flow['properties']['definition'] = defn
    flow['properties']['displayName'] = name
    manifest = json.loads(files['manifest.json'].decode('utf-8-sig'))
    res = manifest['resources']
    fk = next(k for k, v in res.items() if v.get('type') == 'Microsoft.Flow/flows')
    res[fk]['details']['displayName'] = name
    res[fk]['suggestedCreationType'] = 'New'
    manifest['details']['displayName'] = name
    files[dpath] = json.dumps(flow, ensure_ascii=False).encode('utf-8')
    files['manifest.json'] = json.dumps(manifest, ensure_ascii=False).encode('utf-8')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zo:
        for n, data in files.items():
            zo.writestr(n, data)
    out = os.path.join(out_dir, f'{name} - import package.zip')
    with open(out, 'wb') as fh:
        fh.write(buf.getvalue())
    print(f'wrote {out}')


def main():
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    out_dir, check_zip, run_zip = sys.argv[1:]
    cflow, cman = read_pkg(check_zip)
    rflow, _ = read_pkg(run_zip)
    cparams, rparams = trigger_params(cflow), trigger_params(rflow)
    site, checklist_list, runs_list = cparams['dataset'], cparams['table'], rparams['table']
    if rparams['dataset'] != site:
        raise SystemExit('the two packages are on different sites')

    os.makedirs(out_dir, exist_ok=True)
    fields = odo_exprs('field_50')
    fields.update({'item/COFExpiry': later_date('AccCOFExpiry', 'COFExpiry'),
                   'item/BlowerServiceDueKm': '@' + "if(greater(float(coalesce(triggerOutputs()?['body/AccBlowerServiceKm'], 0)), float(coalesce(outputs('Truck')?['BlowerServiceDueKm'], 0))), triggerOutputs()?['body/AccBlowerServiceKm'], outputs('Truck')?['BlowerServiceDueKm'])",
                   'item/TruckServiceDue': later_date('AccTruckServiceDue', 'TruckServiceDue')})
    package(out_dir, 'UpdateTruckFromSubmissions - Checklist',
            definition(site, checklist_list, 'field_1', fields), check_zip)
    package(out_dir, 'UpdateTruckFromSubmissions - Run sheet',
            definition(site, runs_list, 'Title', odo_exprs('EndMileage')), check_zip)
    print(f'  trucks list: "{TRUCKS}" (by title); checklist and run sheet lists by ID from your exports')


if __name__ == '__main__':
    main()
