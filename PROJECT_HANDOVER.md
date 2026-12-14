# Fleet Checklist – Project Handover

Onboarding notes for a Claude Code session picking this project up cold. Read this first, then [PROJECT_HISTORY.md](PROJECT_HISTORY.md) for the day-by-day log.

- Written: 17 Nov 2026. Sources: `PROJECT_HISTORY.md` (last updated 2 Nov 2026), the build scripts, the generated files and file timestamps.
- The folder is **not a git repository**. Nothing is tracked, so treat every file as the only copy.
- Much of the real system lives in the cloud (Microsoft Forms, Power Automate, SharePoint, possibly Power Apps). The local files are specs, generators and helpers. **The live forms and lists have drifted from the generated files** (see [Drift](#6-current-state)).

---

## Contents

1. [Purpose and users](#1-purpose-and-users)
2. [The three forms](#2-the-three-forms)
3. [Tooling in this folder](#3-tooling-in-this-folder)
4. [SharePoint lists and Power Automate flows](#4-sharepoint-lists-and-power-automate-flows)
5. [Power Apps + SharePoint alternative](#5-power-apps--sharepoint-alternative)
6. [Current state](#6-current-state)
7. [Gotchas and quick reference](#7-gotchas-and-quick-reference)
8. [Setting up the Nov 2026 release](#8-setting-up-the-nov-2026-release)

---

## 1. Purpose and users

### What is being replaced

Three paper documents that the truck fleet fills in by hand every day:

| Paper document | Source | Filled in |
| --- | --- | --- |
| **Fleet Pre-Trip Checklist** | SOP DC/16.0 V007, Appendix III "Fleet Checklist" (PDF pages 10–11) | Before a vehicle is started, once per truck per day |
| **Fitness for Driving – Driver Declaration** | A separate scanned paper form ([21102026103050-0001.pdf](21102026103050-0001.pdf)) | By each driver at the start of a shift |
| **Vehicle Run Sheet** | SOP DC/16.0 V007, Appendix II (PDF page 9) | One per truck run, a row per delivery stop |

The SOP is [DC 16.0 DRIVER RESPONSIBILITIES & CUSTOMER SERVICE V007 16.07.2025.pdf](<DC 16.0 DRIVER RESPONSIBILITIES & CUSTOMER SERVICE V007 16.07.2025.pdf>) (11 pages: SOP body p1–6, appendix overview p7, Appendix I competency questionnaire p8, Appendix II run sheet p9, Appendix III fleet checklist p10–11).

### Target design

**Microsoft Forms** (drivers fill in on phones) → **Power Automate** (one flow per form, on each new response) → **SharePoint lists** on a "Fleet Operations" site, where the office reviews and actions them. A Power Apps front end over the same lists was planned as an alternative (section 5).

### Who uses what

| Role | Pre-Trip Checklist | Driver Declaration | Run Sheet |
| --- | --- | --- | --- |
| **Driver** | Fills in the checklist (Yes/No per item, comments per section, odometer, remarks) | Fills in details, answers 14 Yes/No declarations, comments, confirms | Fills in trip details, each stop, return-to-CD details |
| **Team Leader** | – | – | Verifies the run sheet (name in sign-off) |
| **Supervisor** | – | Signs off in the list (Supervisor Name / Date, office-only) and follows up any "No" | – |
| **Fleet Controller / Site Engineer / Manager** | Approves for delivery or sends for repairs (live form section, or office-only list columns) | – | – |
| **Project owner** | Owns forms, flows and lists; builds everything | | |

---

## 2. The three forms

All three are built as Word files laid out for **Forms Quick Import** (forms.office.com → New Form → Quick import → upload .docx → review → Import). Quick Import **cannot update an existing form**: to re-import, create a new form.

### Layout rules (user preferences, apply to all forms)

- Follow the paper documents' wording and item lists **exactly**.
- **Section titles are plain text**: no "Section 1", "Section 2"…
- **No stop numbers** in run sheet section or question titles in the generated file. (The live form later added them, see below.)
- Each check section: originally **one required "select all that apply" checkbox question plus a separate comments question**. Since 23 Oct 2026 the pre-trip checklist uses **one Yes/No question per item** plus a comments question per section (user's choice).
- **No answer lines** (`____`) under text questions (`answer_lines: False`).
- **Every section has a one-line description** right after its heading (stops Quick Import swallowing questions into the description).
- Date questions are named "Date", not "Date (date)".
- Dropped on purpose: sign/date lines (Forms records who and when), the SOP's own document "Reviewed By / Approved By" (document approvals, not per-run sign-off).
- When reporting changes back to the user, **show the resulting question list** so they can check it.

### 2.1 Fleet Pre-Trip Checklist

File: `Fleet Pre-Trip Checklist - MS Forms import.docx` (removed 1 Dec 2026; in git history, or rebuild with `scripts/build_forms.py`)

Current layout in `build_forms.py` (52 questions):

| Section | Questions |
| --- | --- |
| Engine and Transmission | 5 Yes/No items + "Engine and Transmission – comments" |
| Electrical System | 12 Yes/No items + comments |
| Body and Chassis | 6 Yes/No items + comments |
| Brakes and Tyres | 6 Yes/No items + comments |
| Safety Devices | 6 Yes/No items + comments |
| General | 5 Yes/No items + comments |
| Odometer and Remarks | Truck odometer reading before delivery (km); Remarks |
| Declaration by the Site Engineer / Fleet Controller | Approval for Delivery (Approved / Not Approved); Send for Repairs (Send / Don't Send / Other, with details in `SendForRepairsOther` when Other: Pawan, 14 Dec 2026); Manager / Warehouse Controller; Date of Declaration |

- 40 checklist items in total; each section description: "Answer Yes if the item has been checked and is in order. Note any defect in the comments."
- **No opening questions** (Site, Driver, Date, Truck, Fault were removed at the user's request). Driver and check date come from the Forms responder and submission time; truck identification is an open question.
- Page 2 guidance text of the paper form (points 1–6, "defects must be reported" paragraph) was given to the user to paste by hand into a section description.
- **Drift:** the .docx on disk (23 Oct 15:18, 51 questions) still ends with the older "Driver Declaration" section; `build_forms.py` (23 Oct 15:47) was updated afterwards to match the live form's Site Engineer section but the .docx was not regenerated.

Manual settings after import:

| Setting | Where |
| --- | --- |
| **Required** on every Yes/No item (and the Site Engineer questions, though the user may turn those off, see open questions) | Each question |
| (Older checkbox layout only) **Multiple answers** + **Required** on each checkbox question | Each section's checkbox question |
| Convert date questions to **Date** type | Any date that imported as text |
| **Restrictions → Number** on the odometer | Odometer question |

### 2.2 Fitness for Driving – Driver Declaration

File: `Fitness for Driving Driver Declaration - MS Forms import.docx` (removed 1 Dec 2026; in git history, or rebuild with `scripts/build_forms.py`) (19 questions, rebuilt 23 Oct 2026, re-saved through Word).

| Section | Questions |
| --- | --- |
| Driver Details | Driver full name; Employee number; Date |
| Declarations ("I hereby declare that I:") | 14 required Yes/No declarations (licence, rest ≥ 9 h, not impaired, testing, passengers, legislation, false declaration, etc.) |
| Comments | Comments (details of any "No") |
| Driver Sign-off | "I confirm that the declarations above are true and correct." → I agree |

- Supervisor section removed from the form; supervisor fills **Supervisor Name / Supervisor Date** in the list.
- Status: imported, flow built, list populating (see section 6).

### 2.3 Vehicle Run Sheet

File: `Vehicle Run Sheet - MS Forms import.docx` (removed 1 Dec 2026; in git history, or rebuild with `scripts/build_forms.py`) (197 questions). Built from **SOP page 9 (Appendix II)**. Form title "Driver Responsibilities and Customer Service".

| Section | Questions | Notes |
| --- | --- | --- |
| Trip Details | 1–9: Date, Truck #, Driver, Partner, Area, # Of Invoices, START Mileage, Expected Departure Time (CD), Expected Time of Arrival (CD) | |
| Delivery Stop ×18 | 10 per stop: Time Out, Destination, # of Ctns, Arrive Time, Truck Temp (°C), Start Op Time, Complete Op Time, Duration (minutes), HSEQ Observations/Issues/Comments, "Do you have another delivery stop?" (Yes/No) | 18 rows on the paper sheet; last stop has no "another stop?" |
| Return to CD | Time truck returned, END Mileage, Balance invoice, Analog Temp. (°C), Temp. on Plug in (°C), Qty on Balance Delivery, Invoice Balanced with Cashier (Yes/No) | END Mileage moved here from the header (known only at the end) |
| Sign-off | Truck Driver's Name; Verified By: Team Leader Name | |

- Times are **text** ("hh:mm, 24-hour"); Forms has no time type.
- **200-question limit:** Forms allows 200 questions per form. 197 used → only 3 spare. To add fields, drop a stop or a field (e.g. Duration can be computed from start/complete times).

Manual settings after import:

| Setting | Detail |
| --- | --- |
| **Branching** | On each "Do you have another delivery stop?": Yes → next section, No → Return to CD |
| **Restrictions → Number** | Invoices, mileages, # of Ctns, temperatures, Duration, Qty (required, or the flow's number conversion fails) |
| **Required** | The six numeric header/return fields were made Required to match Required list columns |

**Live form differences (made directly in Forms, not in the .docx):**
- **17** stop sections (titles end "- 1" … "- 17"), not 18.
- The 9 flow-read stop questions end in "(S1)" … "(S17)" so Power Automate's dynamic-content picker can tell them apart ("another stop?" not renamed). This relaxes the "no stop numbers" rule.
- Sign-off gained **Date of Drive** and **Date Verified**, plus a **Review and Approval** section (Reviewed By, Date Reviewed, Approved By, Date Approved). No list columns for these yet.
- END Mileage was not seen in Return to CD on 22 Oct; check where it is.

---

## 3. Tooling in this folder

### File map

| File | Date | What it is |
| --- | --- | --- |
| [PROJECT_HISTORY.md](PROJECT_HISTORY.md) | 2 Nov | Running history / decision log |
| [build_forms.py](build_forms.py) | 23 Oct | Generates the Forms Quick Import .docx files |
| [build_lists.py](build_lists.py) | 23 Oct | Generates Excel starter files for creating SharePoint lists |
| [email-templates/](email-templates/) | 23 Oct | HTML email bodies for Power Automate alerts |
| ~~Fleet Pre-Trip Checklist - MS Forms import.docx~~ (removed 1 Dec 2026, in git history) | 23 Oct | Forms import file (stale vs script, see 2.1) |
| ~~Fitness for Driving Driver Declaration - MS Forms import.docx~~ (removed 1 Dec 2026, in git history) | 23 Oct | Forms import file |
| ~~Vehicle Run Sheet - MS Forms import.docx~~ (removed 1 Dec 2026, in git history) | 20 Oct | Forms import file (18 stops; live form has 17) |
| ~~Fleet Pre-Trip Checks.xlsx~~ (removed 1 Dec 2026, in git history) | 23 Oct | List template, 57 columns (generated, sample row only) |
| ~~Driver Declarations.xlsx~~ (removed 1 Dec 2026, in git history) | 23 Oct | List template, 21 columns (generated, sample row only) |
| ~~Vehicle Run Sheets - SharePoint list.xlsx~~ (removed 1 Dec 2026, in git history) | 21 Oct | List template, 18 columns |
| ~~Vehicle Run Sheet Stops - SharePoint list.xlsx~~ (removed 1 Dec 2026, in git history) | 21 Oct | List template, 11 columns |
| ~~Forms Test Data Generator.xlsx~~ (removed 1 Dec 2026, in git history) | 27 Oct | Formula-driven generator of random dummy test responses via pre-filled links |
| [DC 16.0 … V007 16.07.2025.pdf](<DC 16.0 DRIVER RESPONSIBILITIES & CUSTOMER SERVICE V007 16.07.2025.pdf>) | – | Source SOP |
| [21102026103050-0001.pdf](21102026103050-0001.pdf) | 21 Oct | Scan of the paper Fitness for Driving declaration (image only, no text layer) |

### 3.1 `build_forms.py`

- **Purpose:** writes Word XML directly (stdlib `zipfile`) into a minimal .docx that Quick Import understands: Title style = form title, Heading 1 = section, a description paragraph, numbered bold question lines `N. text`, lettered indented options `A. Yes`.
- **Usage:** `python build_forms.py <out_dir> [fleet|run|decl]` (no second argument = all three). Prints `<path>: N questions`.
- **Content lives in the script:** `CHECKS` (pre-trip items), `fleet`, `run` (`stop()` + `STOPS = 18`), `DECLARATIONS`, `declaration`. Each form dict has `file`, `title`, `intro`, `answer_lines`, `sections` = list of `(name, description, [(question, options|None)])`.
- **Dependencies:** Python 3 standard library only.
- **Post-step (manual):** re-save the output through Word so the importer gets a standard Word package (run sheet since 20 Oct, declaration since 23 Oct). Build into a temp folder, then in PowerShell:
  ```powershell
  $w = New-Object -ComObject Word.Application
  $d = $w.Documents.Open("<temp>\file.docx"); $d.SaveAs2("<project>\file.docx", 16); $d.Close(); $w.Quit()
  ```
- **It overwrites files in `<out_dir>`.** Build into a scratch folder first if you only want to inspect.

### 3.2 `build_lists.py`

- **Purpose:** writes .xlsx workbooks (stdlib `zipfile`) for SharePoint → + New → List → **From Excel**. Each has:
  - Sheet **List**: an Excel table of the column headers plus **one sample row** (dummy values like "Sample Driver") so SharePoint can guess types. Delete that row after import.
  - Sheet **Column guide**: internal name, label to show, SharePoint type to pick, choices.
- **Usage:** `python build_lists.py <out_dir> ["List name" ...]`, e.g. `python build_lists.py . "Pre-Trip Checks" "Driver Declarations"`. List names: `Pre-Trip Checks`, `Run Sheets`, `Run Sheet Details`, `Driver Declarations`.
- **Outputs:** `Fleet Pre-Trip Checks.xlsx`, `Vehicle Run Sheets - SharePoint list.xlsx`, `Vehicle Run Sheet Stops - SharePoint list.xlsx`, `Driver Declarations.xlsx`. (PROJECT_HISTORY calls two of these "… - SharePoint list.xlsx"; the script's actual names are the short ones.)
- **Header naming:** short, no spaces (`TruckNo`, `D01Licence`) because SharePoint fixes the internal name at creation and Power Apps uses it. Exception: lists in `SPACED` (`Pre-Trip Checks`, `Driver Declarations`) get spaces inserted ("Check Date" → internal `Check_x0020_Date`) at the user's request.
- **Dependencies:** Python 3 standard library only.

### 3.3 `email-templates/`

Inline-styled HTML bodies for Office 365 Outlook "Send an email (V2)" (paste into the body in code view, replace placeholders with dynamic content).

| File | Use | Placeholders |
| --- | --- | --- |
| [declaration-no-alert.html](email-templates/declaration-no-alert.html) | Compact red alert: a driver answered No to a declaration | `DRIVER`, `EMPNO`, `DATE`, `COMMENTS`, `LIST_LINK` |
| [declaration-no-alert-detailed.html](email-templates/declaration-no-alert-detailed.html) | Same, plus all 14 declarations with Yes/No labels | above + `D01_ANSWER`/`D01_COLOUR` … `D14_…` |
| [flow-failure.html](email-templates/flow-failure.html) | A flow failed, response may be missing | `FLOW_NAME`, `FAIL_TIME`, `RESPONSE_ID`, `RUN_LINK` |
| [preview.html](email-templates/preview.html) | Open in a browser to see all three (Option A, Option B, failure) | – |

Email from the shared mailbox **GFIF-Fleet Checklist**: see 4.6 (set up by IT 1 Dec 2026).

### 3.4 Test data

`Forms Test Data Generator.xlsx`: sheet **Setup** (paste a Forms pre-filled link), sheet **Tests** (20 random dummy responses as pre-filled links). Long pre-filled links (> ~2,250 chars) fail through organisation sign-in (AADSTS90015): blank long answers or use a short link.

---

## 4. SharePoint lists and Power Automate flows

### 4.1 Lists (site "Fleet Operations")

| List | Row = | Key columns | Notes |
| --- | --- | --- | --- |
| **Pre-Trip Checks** (template) | one checklist | Check Date, Truck No, Driver Name, Site, 40 Yes/No Choice columns (prefixed Eng/Elec/Body/Brk/Safe/Gen + number), 6 comments (multi-line), Odometer, Remarks, Approval For Delivery, Send For Repairs, Manager Name, Date Of Declaration, Response ID | 57 columns |
| **Fleet Checklist** (live, Power Apps track) | one checklist | The pre-trip items by section (Engine, Electrical, Body, Brakes, Safety, General), a comments column per section, Odometer | Being set up for the Power Apps form; check its column settings before changing it |
| **Driver Declarations** | one declaration | Decl Date, Driver Name, Employee No, D01…D14 (Yes/No), Comments, Driver Confirmed, Supervisor Name / Supervisor Date (office use) | Live and populating |
| **Run Sheets** | one trip | Title shown as "Truck #", Run Date, Driver, Partner, Area, No of Invoices, Start/End Mileage, Expected Departure/Arrival, Time Returned, Balance Invoice, Analog Temp., Temp on Plug In, Qty on Balance Delivery, Invoice Balanced (Yes/No), Driver Name, Team Leader, Response ID, Active (Yes/No) | Six Number columns Required. List may still be titled "Fleet Operations"; a "Qty on Balance Recovery" typo was to be renamed |
| **Run Sheet Details** (stops) | one stop | Title shown as "Destination", **Run Sheet** (Lookup → Run Sheets, showing ID), Time Out, No of Ctns, Arrive Time, Truck Temp, Start/Complete Op Time, Duration, HSEQ Comments, Active | Replaced "Run Sheet Stops" on 2 Nov after its permissions broke. **No Stop Order** set: sort by ID within a trip |
| Defect Photos (library) | photo | – | Only if photo upload is added |

Design rules:
- **Times** are Single line of text (date-time with dropdowns was offered, not chosen).
- **Internal names are permanent.** Create columns with short no-space names, then change the display name.
- **Indexing / volume:** about 15,000 responses a year for 20 trucks. Index **Date** and **Truck** columns and use filtered views ("Last 7 days", "Open defects") to stay under the 5,000-item view threshold. Add indexes before lists grow.
- **Office-only status columns** (drivers never see them): Status (Open / Approved / Sent for repairs / Fixed), Actioned By, Date Fixed; Supervisor Name/Date on declarations. Template Run Sheets also has Status (In progress / Submitted).
- **Deactivate, don't delete:** an `Active` Yes/No column is used (owner's convention). Created / Created By / Modified / Modified By are SharePoint built-ins.
- Pre-trip ticked items were once planned as one multi-line text column per section ("; "-joined) for flexibility; superseded by one Choice column per item.

### 4.2 Flows (one per form, "When a new response is submitted")

| Flow | Steps | Status |
| --- | --- | --- |
| **Driver Declaration → SharePoint** | Trigger → Get response details → Create item (Driver Declarations) → (Condition: any declaration = "No" → alert) | Working; alert condition was being added 23 Oct; email part on hold |
| **Run Sheet → SharePoint** | Part A: Trigger → Get response details → Create item (Run Sheets). Part B: one block per stop: Condition `empty(Destination (Sn))` is equal to `false` → Create item (Run Sheet Details) with `Run Sheet ID = outputs('Create_item')?['body/ID']` | **Done** (confirmed 26 Oct; rebuilt 2 Nov for Run Sheet Details) |
| **Pre-Trip → SharePoint** | Trigger → Get response details → Create item (Pre-Trip Checks) | All fields mapped; **full test not run** |

### 4.3 Power Apps flow: SaveFleetPhotos

Called from `scrPreTrip` (`frmPreTrip.OnSuccess`) once per photo in `colPhotos` (odometer, 18 accessory photos, any defect photos), after the checklist row is saved:

`'SaveFleetPhotos'.Run(Truck, PhotoType, Item, RecordID, SourceList, {file: {name: "photo.jpg", contentBytes: <image>}})`

| # | Trigger input (When Power Apps calls a flow, V2) | Type | Example |
| --- | --- | --- | --- |
| 1 | Truck | Text | `FT 1234` |
| 2 | PhotoType | Text | `Odometer`, `Accessory`, `Defect` |
| 3 | Item | Text | `Spare Tyre Availability` (accessory column display name) or the driver's description |
| 4 | RecordID | Number | ID of the Fleet Checklist row |
| 5 | SourceList | Text | `Fleet Checklist` |
| 6 | file | File | the photo |
| 7 | RunKey | Text, optional | run sheet `LocalKey` (invoice photos only, added 23 Nov 2026) |
| 8 | StopKey | Text, optional | stop `LocalKey` (invoice photos only, added 23 Nov 2026) |
| 9 | PhotoKey | Text, optional (`text_6`) | a GUID made on the phone when the invoice photo is taken; names the file (invoice photos only, added 11 Dec 2026) |

**Reply (11 Dec 2026):** the flow ends with *Respond to a PowerApp or flow*, output **ItemId** (number) = the saved file's ID. The app reads it as `r.itemid` and deletes a photo from the phone only when it is above 0. Before this the flow had no reply, so the call returned as soon as the flow started and photos whose save then failed were lost (fewer invoice photos than invoices in Fleet Photos). **Duplicate check:** the file is named from PhotoKey, and the flow looks the name up (*Get file metadata using path*) before creating it. A resend after a lost reply reuses the file; a retake has a new key and becomes a new file. Checklist photos (scrHome upload pass, 14 Dec 2026) send PhotoKey `C<RecordID>-<Type>-<Item, letters and digits only>`, which is the same for every try. A call without PhotoKey (older app versions) gets a unique time + random name and no duplicate check. Steps: setup guide §2.3.

In Power Apps the optional inputs (file, RunKey, StopKey) all go in one record as the last argument, named by their internal keys: `'SaveFleetPhotos'.Run(Truck, PhotoType, Item, RecordID, SourceList, {file: {...}, text_4: RunKey, text_5: StopKey, text_6: PhotoKey})` (the tooltip shows `Run(text, text_1, text_2, number, text_3, {file, text_4, text_5, text_6})`). The checklist calls pass only `{file: ...}`.

Inputs 7–8 need two text columns, `RunKey` and `StopKey`, on the library (`scripts/create_runsheet_v2_columns.js`), and *Update file properties* must fill them. Optional inputs can be left out, so scrPreTrip's six-argument call keeps working. After adding them, remove and re-add the flow in the app. The run sheet uploads invoice photos with PhotoType `Invoice`, Item `Stop N · Invoice k`, RecordID = the stop ID (0 if the stop isn't sent yet) and SourceList `Run Sheet Details`.

Setup (not documented before 20 Nov 2026; confirm whether the live flow matches):
- **Library:** a document library on Fleet Operations (planned as "Defect Photos"; "Fleet Photos" fits better now) with columns `Truck` (text), `PhotoType` (text), `Item` (text), `RecordID` (number), `SourceList` (text), internal names typed first.
- **Flow:** instant cloud flow named exactly **SaveFleetPhotos**, trigger *When Power Apps calls a flow (V2)* with the six inputs above **in that order** → SharePoint **Create file** (folder = the library; name e.g. `concat(replace(triggerBody()['text'],' ',''),'_',triggerBody()['number'],'_',triggerBody()['text_1'],'_',formatDateTime(utcNow(),'yyyyMMddHHmmssfff'),'.jpg')`; content = the `file` input's content) → SharePoint **Update file properties** (ItemId from Create file) filling the five columns.
- **Create file settings (fixed 29 Nov 2026):** File Content must be `base64ToBinary(triggerBody()?['file']?['contentBytes'])`. Passing `contentBytes` on its own saved the photo's base64 text as the file, so photos and the run sheet email's invoice attachments would not open. File Name must be unique even for photos sent in the same second (the background upload sends them back to back): `concat(replace(triggerBody()?['text'], ' ', ''), '_', triggerBody()?['text_1'], '_', formatDateTime(utcNow(), 'yyyyMMdd-HHmmssfff'), '_', substring(guid(), 0, 8), '.jpg')`. Photos saved before the fix stay broken; retake them if needed. **Note:** the export `files/workflows/SaveFleetPhotos_20261129090003.zip` predates this fix (seconds-only name, raw `contentBytes`).
- **Current shape (11 Dec 2026):** trigger → Initialize variable `PhotoId` → Compose `File_name` (PhotoKey, or time to the ms + 8 random characters) → *Get file metadata using path* `Find_existing` → Set variable `Found_id` (`PhotoId` = the found ItemId; skipped when there's no file) → Condition `Already_saved` (`PhotoId` > 0; runs after Found_id succeeded or skipped) → True: nothing; False: Create file (name `File_name`, content `base64ToBinary(...)`) and `PhotoId` = its ItemId → Update file properties (Id = `PhotoId`) → Respond `ItemId`. Step by step: setup guide §2.3.
- **In the app:** Studio → Power Automate pane → *Add flow* → SaveFleetPhotos. Re-add it whenever the trigger inputs change.
- Runs with the flow owner's SharePoint connection, so drivers don't need access to the library. Add a co-owner, as for the other flows.
- A checklist with all photos makes ~19 calls; on failure the app shows "Checklist saved, but the photos did not upload" and the checklist itself is kept.

"Loop" for stops: Forms returns one flat response, so there is no array to iterate. Each stop is a **copied block** keyed to its own question IDs (S1…S17). Stops 1–5 were built by hand; 6–17 were generated from a copy of Stop 5's action JSON with question IDs swapped (IDs from the form's question list via browser DevTools → Network), then added with "Paste an action". Any temp files used for that held site/list/connection details and were deleted. Don't keep them in this folder.

Expressions that work:
- Numbers: `if(isFloat(x), float(x), null)` (plain `float()` fails on non-numeric text).
- Yes/No to boolean: `equals(<answer>,'Yes')`.
- Required list columns appear at the top of the Create item card.

Alerts:
- Planned: Fleet Controller alert on defect comments / "Not OK", supervisor alert on any declaration "No", owner alert on flow failure (templates in 3.4).
- Use a **Teams Flow bot post** if email stays blocked.
- Suggested: move manager approval out of the driver's form into a Power Automate **Approval** to the Fleet Controller.

### 4.4 Power Apps flow: SyncAppUser (built and tested 23 Nov 2026)

Called from `scrUsers` (Add person, Save role, Remove access / Give access back). It's the only thing that writes to the App Users list or changes group membership, and it runs under the flow owner's connections, so Admins don't need SharePoint rights of their own. Adding someone to a SharePoint group through the REST API sends **no email**.

`SyncAppUser.Run(Email, Name, Role, Active)` → returns `ok` (Yes/No) and `message` (text).

| # | Trigger input (When Power Apps calls a flow, V2) | Type | Example |
| --- | --- | --- | --- |
| 1 | Email | Email (`triggerBody()['email']`) | the person's sign-in address, lower case |
| 2 | Name | Text (`['text']`) | `Krish Kumar` |
| 3 | Role | Text (`['text_1']`) | `Driver`, `Reviewer`, `Admin` |
| 4 | Active | Yes/No (`['boolean']`) | `true` = has access, `false` = remove access |

Steps:
1. **Caller check.** Get items on App Users, filter `UserEmail eq '@{toLower(triggerOutputs()?['headers']?['x-ms-user-email'])}' and AppRole eq 'Admin' and ActiveYN eq 1`, top 1. If none, respond `ok = false`, "Only admins can manage users", and Terminate. This check is what stops a non-admin from calling the flow directly.
2. **Upsert the App Users row.** Get items filter `UserEmail eq '<email>'`, top 1. If found, Update item (Title = Name, AppRole = Role, ActiveYN = Active); otherwise Create item.
3. **Ensure user.** *Send an HTTP request to SharePoint*, POST `_api/web/ensureuser`, headers `Accept` and `Content-Type` = `application/json;odata=verbose`, body `{"logonName":"<email>"}`. Keep `body('Ensure_user')?['d']?['Id']` and `?['LoginName']`.
4. **Remove from both groups.** Two HTTP POSTs: `_api/web/sitegroups/getbyname('Fleet App Drivers')/users/removebyid(<Id>)`, then the same for `Fleet App Reviewers`. Set each one's *Configure run after* to continue on failure (it fails when the person wasn't in that group).
5. **If Active:** HTTP POST `_api/web/sitegroups/getbyname('<group>')/users`, body `{"__metadata":{"type":"SP.User"},"LoginName":"<LoginName>"}`. Use group `Fleet App Drivers` for Driver and `Fleet App Reviewers` for Reviewer/Admin.
6. **Sharing the app is done by hand** (decision 27 Nov 2026, few users): after adding someone on Manage users, Power Apps > Apps > ... > Share, add them as a User (not Co-owner), tick the invitation email, and share nothing from the data panel. To remove someone, untick Active on Manage users **and** remove them in Share. (Automating it with *Power Apps for Makers > Edit App Role Assignment* or a security-enabled group was considered and not built.)
7. **Respond to a PowerApp or flow:** `ok = true`, `message` = for example "Added to Fleet App Drivers".

Removing access keeps the person's past records (Created By doesn't change) and keeps the App Users row with Active = No.

Setup: run `scripts/setup_app_permissions.js` (groups, permission levels, list permissions) once before the flow is used. In the app: Power Automate pane → Add flow → SyncAppUser, and Add data → **Office 365 Users** (the people search on scrUsers).

### 4.5 Run sheet submission email flow

**Run Sheet - Submission email** is an automated flow, built by the user before this release. It isn't called by the app.

**What it does today:**
- **Trigger:** SharePoint *When an item is created or modified* on Run Sheets. Trigger conditions: Status = Open, Time returned and End mileage filled in, and Submission Emailed not yet true.
- **Email:** gets the run's stops (`RunSheetID eq` the run's ID, by StopOrder) and emails a header table plus a stops table. Temperatures above −15 °C and unloading over 15 minutes get a ⚠. It goes to the fleet team from the flow owner's mailbox.
- **Mark as sent:** an *Update item* sets Submission Emailed (it also re-writes No of invoices and Start mileage, which are required columns).

**Changes for the Nov 2026 release (not built yet):**
- **Wait for the whole run** (since 1 Dec 2026: one check a minute, up to 15 checks, then it sends what has arrived; set by `scripts/fix_runsheet_email_photos.py`). Drivers are add-only, so the app creates the trip already Open, then its stops, then any invoice photos still waiting. The fixed 1-minute Delay becomes a *Do until* that checks every 2 minutes, for up to about an hour, until the run's stops reach `NoofStops` and its distinct invoice photos (Fleet Photos, `RunKey`) reach `NoofInvoicePhotos`. The app writes `NoofStops`, `NoofInvoicePhotos` and `RunKey` onto the trip when it creates it.
- **Invoice photos on the email.** The flow takes the run's invoice photos from Fleet Photos (by `RunKey`, newest copy per stop and slot) and attaches them as JPEGs named `Stop<N>_Invoice<k>.jpg`, as many as fit in about 19 MB. The email says "Invoices: N photos, M attached" and links to Fleet Photos filtered to the run (`AllItems.aspx?FilterField1=RunKey&FilterValue1=…`). Only the SharePoint and Outlook connections are used.
- **No invoice PDF (24 Nov 2026).** Every standard (non-premium) route was tried and fails in this tenant: OneDrive *Convert file* (the flow owner's OneDrive connection doesn't work), Word Online (Business) *Convert to PDF* (not in the M365 licence) and SharePoint `?format=pdf` through *Send an HTTP request to SharePoint* (302 redirect the connector can't follow). Revisit only if one of those becomes available.
- **Update item** moves out of the *For each* over the stops. Today it updates the same run once per stop.
- **Optional failure email** to the flow owner.

The app no longer calls a flow for this, so it works even if the driver closes the app straight after submitting.

**Build steps:** click-by-click in [files/instructions/Setup guide - Nov 2026 release.md](<files/instructions/Setup guide - Nov 2026 release.md>), Step 2.2.

**Invoice photos that won't open (fixed 1 Dec 2026):** photos saved before the SaveFleetPhotos fix (29 Nov) are base64 text with a .jpg name. `scripts/fix_runsheet_email_photos.py files/workflows "<export>.zip"` builds an Update package whose email decodes such files before attaching them (Stored_text / Photo_bytes in For_each_invoice), sets Title on Update item, and also alerts when the Condition is skipped.

### 4.5b Automated flows: UpdateTruckFromSubmissions (29 Nov 2026)

Keeps **GF Fleet Trucks** current from what drivers submit, so the app can pre-fill it next time: `LastOdometer` / `LastOdometerDate` (checklist Odometer reading, run sheet End mileage) the COF and truck service due dates, and the blower service due km. Drivers can't edit the Trucks list, so the app doesn't write it; these two flows run as their owner, who needs edit rights on GF Fleet Trucks. A lower odometer never replaces a higher one, and a due date only moves **later**, so a typo or an old snapshot can't overwrite the office's newer date. Columns come from `scripts/create_trucks_list.js` (run it first).

Build them by hand: import packages made by `scripts/build_truck_update_flows.py` were refused (29 Nov 2026). Both flows are optional: without them the app still works, the odometer and Start mileage just aren't pre-filled.

**Flow A: from checklists.** Automated cloud flow, name `UpdateTruckFromSubmissions - Checklist`.
1. Trigger: SharePoint **When an item is created**, list **Fleet Checklist**.
2. **Get items**: list **GF Fleet Trucks**, Filter Query `Title eq '@{triggerOutputs()?['body/field_1']}'`, Top Count `1`. Rename it `Get_truck`.
3. **Condition**: `length(outputs('Get_truck')?['body/value'])` is greater than `0`.
4. If yes, **Compose** named `Truck` = `first(outputs('Get_truck')?['body/value'])`.
5. **Update item**: list **GF Fleet Trucks**, Id `outputs('Truck')?['ID']`, Title `outputs('Truck')?['Title']` (Update item needs the required Title), then these fields as expressions:
   - Last odometer (km): `if(greater(float(coalesce(triggerOutputs()?['body/field_50'], 0)), float(coalesce(outputs('Truck')?['LastOdometer'], 0))), triggerOutputs()?['body/field_50'], outputs('Truck')?['LastOdometer'])`
   - Last odometer date: `if(greater(float(coalesce(triggerOutputs()?['body/field_50'], 0)), float(coalesce(outputs('Truck')?['LastOdometer'], 0))), triggerOutputs()?['body/Created'], outputs('Truck')?['LastOdometerDate'])`
   - COF expiry: `if(and(not(empty(triggerOutputs()?['body/AccCOFExpiry'])), or(empty(outputs('Truck')?['COFExpiry']), greater(ticks(triggerOutputs()?['body/AccCOFExpiry']), ticks(outputs('Truck')?['COFExpiry'])))), triggerOutputs()?['body/AccCOFExpiry'], outputs('Truck')?['COFExpiry'])`
   - Blower service due (km) (a km figure since 30 Nov 2026, the higher one wins): `if(greater(float(coalesce(triggerOutputs()?['body/AccBlowerServiceKm'], 0)), float(coalesce(outputs('Truck')?['BlowerServiceDueKm'], 0))), triggerOutputs()?['body/AccBlowerServiceKm'], outputs('Truck')?['BlowerServiceDueKm'])`
   - Truck service due: the same with `AccTruckServiceDue` / `TruckServiceDue`.
6. Save, turn on.

**Flow B: from run sheets.** Same pattern, name `UpdateTruckFromSubmissions - Run sheet`.
1. Trigger: **When an item is created**, list **Run Sheets**.
2. **Get items** `Get_truck` on GF Fleet Trucks, Filter Query `Title eq '@{triggerOutputs()?['body/Title']}'`, Top Count `1`; Condition and Compose `Truck` as above.
3. **Update item** with Title as above and only Last odometer (km) / Last odometer date, using `EndMileage` instead of `field_50`.

Test: submit a checklist with a higher odometer than the truck's, wait a minute, check GF Fleet Trucks; then open a new checklist for that truck: the odometer box is pre-filled with it and shows "Last reading … km on …".

### 4.5c Fleet Checklist review spreadsheet (template)

`files/workflows/Fleet Checklist review template.xlsx` is the empty workbook the 4.5d flow copies for each signed-off checklist and fills with one row. It has one sheet, `Checklist`, holding a table named **`tblChecklist`** (headers only) whose columns come from `scripts/checklist_export_columns.py`. Failed items, driver comments and the defects count come first, No answers and a defects count above 0 show red, and the header row and first 9 columns are frozen. Rebuild it after any checklist item change with `py -3 -I scripts/build_checklist_review_template.py files/workflows`, then upload it again. It goes on the Fleet Operations site in its own library **Fleet Checklist Exports** (URL `/ChecklistExports`), folder `_template` (the path 4.5d step 2 reads; the filled copies are saved at the root of the library), replacing the old file. A separate library, not a folder in Documents, so the flow's account needs no access to management's documents (1 Dec 2026). **Don't rename the table `tblChecklist`, the sheet or the headers, and don't add rows in Excel**: the flow's "Add a row into a table" step finds the table by name and the columns by header. The red highlights are conditional formats on row 2 that grow with the table.

### 4.5d Fleet Checklist Submission: review spreadsheet and email (1 Dec 2026)

**Fleet Checklist Submission** (automated, trigger: Fleet Checklist item modified, Approval for Delivery set and `MEXSent` not true) emails a signed-off checklist for entry into MEX, then sets `MEXSent`. Changes asked for by the logistics manager (1 Dec 2026): items in the inspection form's order, driver comments shown prominently, failed items first, a Defects count column, failed items in red.

**Part 1: import package (no designer work).** `scripts/build_checklist_mex_flow.py` rebuilds the flow from an export:
- **Columns** come from `scripts/checklist_export_columns.py` (the same list the Excel template is built from): Checklist ID, Submitted, Truck number, Driver name, Site, **Defects count, Failed items, Driver comments**, Other comments, then every other item in the app's order and wording, then the sign-off.
- **Driver comments** come from **GF Fleet Checklist Defects** (Get items, `ChecklistID eq` the checklist's ID): "Item: comment" per No, joined with "; ". Items are named with the app's wording (fallback: the row's Title).
- **Email:** under the opening paragraph, "Defects: N" in large red text and a table of each failed item with the driver's comment, rows red (#FADBD8 / #9C0006), plus the driver's remarks; or a green "Defects: 0 - no defects". The old "Items answered No" row is gone. To, CC, Subject and the rest of the body are unchanged.
- **Send for Repairs** (14 Dec 2026): a `Send_for_repairs_text` Compose gives the chosen value, or "Other: <details>" (from `SendForRepairsOther`) when Other was chosen. The row's Send For Repairs column and the email's "Send for repairs" row both use it, so the CSV / .xlsx columns are unchanged.
- **Excel_row** step: the same row as a {header: value} object, for Part 2.
- The CSV attachment stays (new column order), so the email works before Part 2 is done.

Steps:
1. **Export the live flow first** (My flows → Fleet Checklist Submission → Export → Package (.zip)) and save it in `files/workflows/`. The builder keeps the exported To/CC, so an old export would undo later recipient changes.
2. `py -3 -I scripts/build_checklist_mex_flow.py files/workflows "files/<export>.zip"` → `files/workflows/Fleet Checklist Submission - fixed package.zip`.
3. Import → Import Package (Legacy) → Update the existing flow → pick the SharePoint and Office 365 Outlook connections → Import. Open the flow and check the recipients.
4. The flow owner needs Read on **GF Fleet Checklist Defects**. If *Get_defect_comments* fails with "list not found", open it and pick the list from the drop-down (the package names it by title).

**Part 2: the .xlsx attachment with red cells (by hand in the designer).** The red highlight needs a real .xlsx, written by the Excel Online (Business) connector, which can't be added by package. Copy file can't rename, so the template is read and written as a new file.
1. **Library and template:** on the Fleet Operations site: **+ New → Document library**, name it `ChecklistExports` (no spaces: the name becomes the URL, as with column internal names), then Library settings → name = `Fleet Checklist Exports`. Permissions for this document library → Stop Inheriting Permissions → grant the flow's account (System.Application) **Edit**, no invitation email. Optional: Fleet App Reviewers Read, to browse past spreadsheets. In it create folder `_template`. Make the template with `py -3 -I scripts/build_checklist_review_template.py files/workflows` (the copy in `files/workflows/` is not kept) and upload `files/workflows/Fleet Checklist review template.xlsx` there (table `tblChecklist`; do not rename the headers, they must match `checklist_export_columns.py`). The flow's account needs Edit on the library.
2. Open the flow → Edit. Under **Final_CSV** click **+** → Add an action → SharePoint **Get file content using path**: Site Address = Fleet Operations, File Path = browse to `/ChecklistExports/_template/Fleet Checklist review template.xlsx`. Rename it `Get_template`.
3. **+** → SharePoint **Create file**: Site Address = Fleet Operations, Folder Path = `/ChecklistExports`, File Name = expression `concat('Fleet Checklist ', coalesce(triggerOutputs()?['body/field_1'], 'No truck'), ' ', convertFromUtc(utcNow(), 'Fiji Standard Time', 'yyyy-MM-dd HHmm'), ' ID', triggerOutputs()?['body/ID'], '.xlsx')`, File Content = expression `body('Get_template')`. Rename it `Create_xlsx`.
4. **+** → Excel Online (Business) **Add a row into a table** (sign in to create the Excel connection if asked): Location = the Fleet Operations site, Document Library = Fleet Checklist Exports, File = expression `outputs('Create_xlsx')?['body/Id']`, Table = **Enter custom value** `tblChecklist`. Because the file is dynamic the designer shows **Row** as one box: expression `outputs('Excel_row')`. Rename it `Add_checklist_row`. (If it reports the file not found, use `outputs('Create_xlsx')?['body/Path']` for File; if it reports the file locked, add a 10-second **Delay** before this step.)
5. **+** → SharePoint **Get file content**: Site Address = Fleet Operations, File Identifier = expression `outputs('Create_xlsx')?['body/Id']`. Rename it `Get_xlsx`.
6. Open **Send_an_email_(V2)** → Attachments → **+ Add new item**: Attachments Name = expression `outputs('Create_xlsx')?['body/Name']`, Attachments Content = expression `body('Get_xlsx')`. Keep the CSV attachment until the .xlsx is confirmed with the logistics manager, then delete that item.
7. Check the order is Final_CSV → Get_template → Create_xlsx → Add_checklist_row → Get_xlsx → Send_an_email_(V2) → Update_item. Save.
8. **Test:** sign off a test checklist with two items answered No (with comments). The email shows "Defects: 2" and a red table with both comments; the attached .xlsx has Defects count 2, the failed items and comments in columns F–H and the No cells red; a copy is in the Fleet Checklist Exports library.

**Rebuilding later** (e.g. after a checklist item change): export the live flow again and run the builder on that export. It keeps the Part 2 steps (anything between Final_CSV and the email) and the email's .xlsx attachment as they are; any other step it doesn't know stops it, rather than being dropped.

### 4.6 Licensing, ownership, service account

- **Drivers ideally have Microsoft 365 accounts** (Frontline F1/F3 are cheaper): Forms then records who submitted and when, and file upload (photos) works only on organisation-only forms. Confirm with IT.
- Forms + standard SharePoint/Outlook/Teams connectors run on standard M365 licences. Anything premium (Dataverse, premium connectors, Power Apps offline-first on Dataverse) needs Power Apps/Automate premium licences: check before designing for it.
- **Ownership:** create forms under a Microsoft 365 group / Team (e.g. "Fleet Operations"), not a personal account, so the organisation owns them.
- **Flows:** the owner's team are co-owners (1 Dec 2026). The flows move to the service account **System.Application** one at a time (steps below), so they survive staff changes.
- **Email (IT, 1 Dec 2026):** the new shared mailbox **GFIF-Fleet Checklist** sends the flows' emails.

  | Account | On GFIF-Fleet Checklist |
  | --- | --- |
  | System.Application (service account the flows run as) | Full Access + Send As |
  | Project owner | Full Access only (reads the mailbox, Sent Items and replies; **cannot send as it**) |

  So the email step must use a **System.Application** Outlook connection: **Send an email from a shared mailbox (V2)** with Mailbox address = GFIF-Fleet Checklist (preferred: the email is kept in the mailbox's Sent Items), or **Send an email (V2)** with **From (Send as)** = GFIF-Fleet Checklist. With the owner's own connection it fails. **For flows rebuilt by a package builder (Fleet Checklist Submission, run sheet email) keep Send an email (V2) and set From (Send as)**: the builders look for that step by name. Ask IT to turn on Sent Items copies for Send As on the mailbox (`MessageCopyForSentAsEnabled`) so those emails are also kept in its Sent Items. The shared-mailbox action needs Full Access as well as Send As (without it: "The specified object was not found in the store", 27 Nov 2026). New mailbox permissions can take up to an hour to apply.
- **Moving a flow to System.Application** (Fleet Checklist Submission first; Run Sheet - Submission email once its invoice photos are confirmed):
  1. Check the flow works under the owner's account first (latest package imported and tested).
  2. A site Owner grants System.Application directly (not through a group) on each list the flow uses: **Fleet App Reviewer** on the record lists (Fleet Checklist, GF Fleet Checklist Defects, Run Sheets, Run Sheet Details: they are "read only items created by the user", so plain Edit would only see its own items and the trigger would never fire), **Edit** on the Fleet Checklist Exports library (and on Fleet Photos if SaveFleetPhotos moves), and Owner as well if SyncAppUser moves (it manages the SharePoint groups). Membership of Fleet App Reviewers also works for the record lists (it gives Fleet App Reviewer on them, Read on Fleet Photos); SyncAppUser and the setup script never remove members, so it stays. Not the Members group, and not Documents (management's files). IT confirms its licence (Power Automate included) and who holds its sign-in (with MFA).
  3. At a quiet time: add System.Application as **co-owner**, then turn the flow **off**.
  4. Sign in to Power Automate **as System.Application** (private window), open the flow from **Shared with me** > Edit.
  5. Switch the trigger and every SharePoint, Excel Online and Outlook action to a new System.Application connection, and change the email step as above. No action may still show the owner's connection.
  6. Save, turn **on** (it may catch up checklists submitted while it was off), and test: the email comes from GFIF-Fleet Checklist and is in its Sent Items.
  7. Keep the team as co-owners; remove the owner's old connections from the flow once the test passes. Note who holds System.Application's sign-in: a password or MFA change means signing the connections in again.
  8. Any later package import asks for connections again: pick System.Application's.
- Rough effort: lists 1–2 h, importing/configuring forms ~1 h, each flow ~½ day, QR codes per truck ~1 h, pilot 1–2 trucks for a week.

---

## 5. Power Apps + SharePoint alternative

On 21 Oct 2026 the user chose **Power Apps + SharePoint lists** over Forms + Power Automate, mainly for offline use and control over truck/driver/date. Work then continued on Forms + flows (working by 26 Oct), and in mid-November Power Apps work resumed on the **Fleet Checklist** list. **Both tracks exist; confirm with the user which is the go-live path.**

| Phase | Content | State |
| --- | --- | --- |
| 0. Spec | The Forms .docx files are the question spec | Done |
| 1. Lists | Create lists from the `build_lists.py` templates (short internal names, stops in their own list linked by run-sheet ID + stop order) | Run sheet + declaration lists exist; Fleet Checklist list being set up |
| 2. Canvas apps | One screen/app per form over the lists; app fills Driver (signed-in user), Date (today), Truck (dropdown or QR code); run sheet adds any number of stops | In progress for pre-trip checklist (status unknown) |
| 3. Offline | Canvas app offline mode (SaveData/LoadData queue, or Dataverse offline if licensed) | Not started; Forms cannot submit offline |
| 4. Pilot | 1–2 trucks for a week, then roll out | Not started |
| Extras | Defect photo upload, Power BI dashboard | Ideas |

Offline completion estimates given to the user (22 Oct): run sheet online-only ~60%, both forms with pilot ~45%, true offline ~35%.

### Power Apps run sheet (18 Nov 2026)

- One screen, [screens/scrRunSheet.txt](screens/scrRunSheet.txt), with three tabs: **Trip** (creates/updates the parent row in `Run Sheets`) → **Stops** (each stop saved straight to `Run Sheet Details`, linked by the `RunSheet` lookup, numbered by `StopOrder`; no limit, runs are typically ~70 stops) → **Return to CD** (footer fields, then submit).
- Column names come from the live lists (dumped 18 Nov with [scripts/list_columns.js](scripts/list_columns.js)), not the old Excel list templates (removed 1 Dec 2026). Odd internal names: `NoofInvoices`, `AnalogTemp_x002e_`, `TemponPlugIn`, `QtyonBalanceRecovery` (shown as "Qty on Balance Delivery"), `ActiveYes_x002f_No`, `NoofCtns`. Truck number is `Title` on Run Sheets; destination is `Title` on Run Sheet Details. `InvoiceBalanced` is Yes/No (Boolean).
- Status: the app writes **Open** on submit (same as Forms submissions: waiting for the Team Leader), and the office sets **Closed**. Since 23 Nov 2026 nothing is written before submit (drivers are add-only), so **In Progress** is no longer used; it stays in the Status choices for older rows.
- End Mileage, Analog Temp., Temp on Plug In and Qty on Balance Delivery must **not** be Required in SharePoint, or the run can't be saved at the start. The app enforces them on the Return to CD tab instead.
- Home's Run sheet button reopens the run saved on the phone. It no longer reopens an "In Progress" run from SharePoint, because finishing it would mean editing that row. Finish or clear any run started on the old version before switching.
- Team Leader verification (`TeamLeader`, `DateVerified`, review/approval columns) is still to be built on a review screen.


### Power Apps driver declaration (19 Nov 2026)

- [screens/scrDecl.txt](screens/scrDecl.txt) writes to `Driver Declarations`. That list was created from Excel, so its internal names are `field_N`: `Title` = driver name, `field_0` Decl Date (date-time), `field_2` Employee No, `field_3`…`field_16` = D01…D14 (single line of text, "Yes"/"No"), `field_17` Comments (single line of text, 255 max), `field_19`/`field_20` Supervisor Name/Date (office only).
- Wording is from [files/official-docs/Fitness for Driving Driver Declaration Form.pdf](<files/official-docs/Fitness for Driving Driver Declaration Form.pdf>). Each statement is a checkbox (ticked = "Yes", unticked = "No"); any unticked statement makes Comments required and warns the driver to tell their Supervisor. The 40 checklist items on scrPreTrip are checkboxes too (19 Nov 2026); Approval for Delivery and Send for Repairs stay drop-downs. Employee No is pre-filled from the driver's last declaration.


### Power Apps review and sign-off (19 Nov 2026)

- [screens/scrReview.txt](screens/scrReview.txt): three tabs, each with a Waiting / All filter.
  - **Checklists**: `Fleet Checklist` rows without Approval for Delivery (`field_52`) are "waiting". Tapping one opens scrPreTrip in review mode (unchanged).
  - **Run sheets**: `Run Sheets` with Status "Open" are waiting. The detail view shows the run and its stops from `Run Sheet Details` (red = above -15 °C or unloading over 15 min). **Verify run sheet** sets `TeamLeader` = reviewer, `DateVerified` = now, Status "Closed".
  - **Declarations**: `Driver Declarations` without Supervisor Name (`field_19`) are waiting; any "No" answer shows in red. **Sign off** sets `field_19` = reviewer, `field_20` = now.
- Anyone who opens the screen can sign off until roles/permissions are added. Reviewed By / Approved By on Run Sheets are not used yet.

### Meeting changes (23 Nov 2026, from the review with Pawan's team)

**Fleet Checklist.** The screen is now generated, not hand-edited:
- [scripts/checklist_items.json](scripts/checklist_items.json) is the single source for item order, section, wording, optional instruction line (empty for now), photo rule, who answers it, weekly flag and truck-type rule.
- `py -3 -I scripts/build_pretrip_screen.py screens` rebuilds [screens/scrPreTrip.txt](screens/scrPreTrip.txt). **Change the JSON and regenerate; don't edit scrPreTrip.txt by hand.**
- The proposed wording for Pawan's approval is in [files/official-docs/Fleet Checklist - item wording for approval.docx](<files/official-docs/Fleet Checklist - item wording for approval.docx>). The screen shows each column's SharePoint display name, so approved wording is applied by renaming columns (`scripts/create_checklist_v2_columns.js`, rename mode), with no app change.
- Sections in order, following the driver around the truck (24 Nov 2026): Truck and driver + **In the cabin** (licence, odometer, controls, glass, cleanliness, and the Safety and General items kept in the cabin), **Expiry and weight stickers** (next service km, COF, blower, truck service, Net/Gross weight photo), **Walk-around 1: Electrical**, **Walk-around 2: Body and engine** (bumpers, fluids, leaks, chassis, PTO, freezer/dry box, load area), **Walk-around 2: Tyres and tools**, Accident Imagery, Truck Profiles, Other comments. Accessory Checks that repeated an earlier item replace it (the old column is hidden); the rest sit where the driver finds them, so there's no separate Accessory section.
- Every item has a Yes and a No box, with nothing ticked at the start. Each item is worded as what the driver should see, 7 words at most (for example "No new dents or cracks"), so No always means a problem. The comment box (inside the item's card) opens on No (Accident damage also needs photos on No). Each No is saved as a row in the **GF Fleet Checklist Defects** list after the checklist is saved, not in a column. Submit waits until every item is answered, every comment is filled, Site and odometer are filled, and every required photo is taken.
- New columns: `LicenceValid`, `CabGlassDriver`, `CabGlassPassenger`, `CabTilt`, `AccidentDamage` (`scripts/create_checklist_v2_columns.js`). The earlier `…Cmt` comment columns were dropped for the Defects list; if any were already created they are unused and can be deleted.
- Hidden but kept in SharePoint: Money Box (`field_48`) and the per-section comment columns.
- The truck number is locked to the truck chosen on Home, and Site is required.
- **Weekly reviewer-only items:** Cabin tilting (`CabTilt`) and Underneath greasing (`field_44`). Drivers don't see them. When a reviewer opens a checklist, the app looks for a signed-off checklist for the same truck in the same Monday–Sunday week with that item = Yes. If one exists, it shows "… inspection conducted on {date} by {name}" (from that record's `field_55` / `field_54`) instead of the boxes.
- **Photos:** a retake replaces the earlier photo. There is one photo per tyre (count from the Trucks list, 6 if the truck isn't listed), four profile photos and any number of accident photos.

**GF Fleet Checklist Defects list** (`scripts/create_checklist_defects.js`):
- One row per checklist item answered No: Title = item wording, `ChecklistID` (the Fleet Checklist row's ID, indexed), `Truck` (indexed), `ItemField` (the item's internal column name), `Comment`. No status or audit columns (user's decision); SharePoint's Created / Created By record when and by whom.
- Drivers add only (Fleet App Driver level, own items); Reviewers view, add and edit everyone's (Fleet App Reviewer).
- The driver's rows are written in `frmPreTrip.OnSuccess` after the checklist row exists (two-step save). Any row or photo that fails is queued on the phone and resent from Home (see Checklist improvements below). The weekly reviewer items add their row from Save sign-off.
- When a reviewer opens a checklist, `OnVisible` loads its rows into `colCheckDefects` and each comment box shows its row's comment, view-only.

**GF Fleet Trucks list** (`scripts/create_trucks_list.js`):
- Columns: Title = truck number ("FJ 101" format), `TruckType` (Ambient/Frozen), `NoOfTyres`, `ActiveYN`, due dates `COFExpiry`, `BlowerServiceDue`, `TruckServiceDue` (date only). Rerun the script on the existing list to add the new columns; the optional CSV can carry `COF,BlowerService,TruckService` dates (new trucks only).
- Drivers have Read. Fleet App Reviewers have Fleet App Reviewer (edit items) so the office keeps the due dates current; the script removes their old Read grant.
- scrPreTrip looks up the truck into `varTruckInfo`. It sets the tyre-photo count and hides items whose truck type doesn't match. Today only Blower service due and Plug wire are Frozen-only, as placeholders until Krish confirms. Krish provides the full truck table.

**Run sheet:**
- Trip tab: "Actual times" with Actual departure time only (still stored in `ExpectedDeparture`). `ExpectedArrival` is no longer filled; Time returned is the arrival.
- Every time field is two boxes, HH : MM, joined into "HH:MM".
- Stop order: Arrive time first, "Time left the premises" (`TimeOut`) last.
- New per-stop **No. of invoices** (`NoofInvoices` on Run Sheet Details), with one in-app camera photo per invoice. There's no gallery access, so drivers can't upload old pictures.
- The truck number is locked when it came from Home.
- Invoice photos are queued on the phone and uploaded on every sync (see CLAUDE.md, Offline). The trip also records `NoofStops`, `NoofInvoicePhotos` and `RunKey`, so the existing **Run Sheet - Submission email** flow (4.5) can wait for the whole run and attach its invoice photos.

**Checklist improvements (23 Nov 2026, approved by the user):**
- **Due dates from the truck.** COF expiry, Blower service due and Truck service due (`"truckDate"` in the JSON) show the truck's date read-only with **Expired** (red), **Due within 30 days** (amber) or **OK** (teal); no date picker or photo, and the date is saved on the checklist as a snapshot. If the truck isn't listed or the date is blank, the old date picker + required photo come back.
- **Draft on the phone.** Answers, comments, dates and header fields are saved on the phone as the driver goes ("fcCheckDraft", photos "fcCheckPhotos"). If the app closes, Home shows "You have an unfinished checklist for <truck> started <time>" with **Carry on** and **Discard** (tap twice). Start fleet checklist stays disabled until the draft is finished or discarded. Defect rows and photos that fail after the checklist row is saved are kept on the phone ("fcCheckRetry", "fcCheckRetryPhotos") and resent from Home when there's signal, which closes the two-step-save gap.
- **One section per page.** 8 pages for drivers (Truck and driver + In the cabin on page 1), 7 when reviewing (no Truck Profiles page). Footer: progress label "Section 3 of 8 · Walk-around 1: Electrical" with a thin bar, **Back** / **Next**, "N still to do" for the page (Next is never blocked), and on the last page Submit plus **Go to it**, which jumps to the page of the first missing item. Sign-off cards are on the last page.

**Daily review:**
- List **GF Fleet Daily Reviews** (`scripts/create_daily_reviews.js`): Title = driver, `DriverEmail`, `ReviewDate`, `Stars` 1–5, `Comment`, `ReviewerName`, `ActiveYN`. Reviewers add and edit; Drivers read.
- scrReview has a 4th tab, **Daily review**. It lists drivers who submitted anything on the chosen date, matched by Created By email. To avoid delegation warnings it looks within the newest 500 rows of each list (checklists, run sheets, declarations), so very old dates may show fewer drivers. scrPreTrip's weekly cabin-tilt / greasing lookup likewise reads the truck's newest 50 checklists. The reviewer picks 1–5 stars and an optional comment, and Save creates the driver's row for that date or updates it.
- scrHome shows the driver their latest review from the last 7 days (not today) until they tap "Got it". Dismissals are saved on the phone ("fcSeenReview").
- A driver could read other drivers' reviews by opening the list in SharePoint. Per-item permissions would need a flow.

**Deferred:**
- Reading COF and blower due dates by scanning needs samples of both labels. A QR code or barcode on the label can use the existing scanner; printed text needs AI Builder (premium).
- Document scanning of invoices (edge detection) also needs AI Builder.

**Phase 2: Driver Assessment (not built):**
- A monthly fitness-to-drive assessment.
- New `Assessor` role: an AppRole choice plus a SharePoint group, with SyncAppUser extended.
- An assessments list and screen.
- A driver who fails can't start a checklist or run sheet that month.
- Assessors get a reminder (scheduled flow or banner) of drivers with no assessment this month.

---

## 6. Current state

*Rewritten 27 Nov 2026. The Forms track (sections 2-3) is no longer the main path; the Power Apps canvas app is.*

### Done

- Power Apps canvas app (phone): Home (truck scan, registered trucks only, role lookup, checklist draft resume), Fleet checklist (one section per page, explicit Yes/No, defects list, photos, truck due dates), Photos, Run sheet (offline, invoice photos), Driver declaration, Review and sign-off, Manage users, in-app manual (scrHelp; screenshots still to take).
- SharePoint lists on Fleet Operations: Fleet Checklist, GF Fleet Checklist Defects, Run Sheets, Run Sheet Details, Driver Declarations, GF Fleet Checklist App Users, GF Fleet Trucks, GF Fleet Daily Reviews, Fleet Photos library; groups Fleet App Drivers / Fleet App Reviewers, drivers add-only.
- Flows: SaveFleetPhotos, SyncAppUser, Run Sheet - Submission email v2 (invoice photos attached; no invoice PDF, see 4.5).
- Access: the first 5 users are registered on Manage users and the app is shared with them by hand (27 Nov 2026).
- 27 Nov fixes: comment box no longer closes and loses its text (draft rows updated in place), faster camera open/close, tabs and buttons fit a 360 px phone, Fleet Checklist columns made optional in SharePoint. Paste and publish the changed screens if not done yet.

### Open

- Move the flows to **System.Application** and send from **GFIF-Fleet Checklist** (mailbox and permissions set up by IT 1 Dec 2026; steps in 4.6). Fleet Checklist Submission first; the run sheet email after its invoice photos are confirmed.
- Manual screenshots; daily SharePoint views (stops, driving and waiting time); Trade Issue and MEX reporting emails; Phase 2 Driver Assessment.
- Waiting on Krish (Ambient/Frozen items, final wording, COF label barcode), office (COF and service dates), Pawan (wording sign-off before the rename).
- Co-owner / service account on every flow; merge the branch into `main`; pilot 1-2 trucks for a week.

## 7. Gotchas and quick reference

### Gotchas

| Issue | What to do |
| --- | --- |
| Quick Import treats text right after a heading as the section description | Always put one description paragraph after each Heading 1 |
| Quick Import can't update a form | Import into a new form; then redo manual settings |
| Forms 200-question limit | Run sheet is at 197 (file) |
| Identical question names across stops | Unusable in Power Automate's picker: suffix "(Sn)" |
| Forms answers are text | `if(isFloat(x), float(x), null)`; add Number restrictions in Forms |
| Phone: "Download couldn't finish… Offline profile not available" | App setting **Can be used offline** is on (Dataverse only). Turn it off, Save, Publish; on the phone close Power Apps, reopen with signal and refresh (30 Nov 2026) |
| "Send an email from a shared mailbox" → Unauthorized | The connection's account has no Send As. On GFIF-Fleet Checklist only System.Application has it: use its connection, not the owner's. New permissions can take up to an hour |
| "Send an email from a shared mailbox" → "The specified object was not found in the store" | Also needs Full Access; or use Send an email (V2) with From (Send as) |
| Mail connector "Send an email notification (V3)" → 401 for new tenants | Don't use it; use Outlook "Send an email (V2)" or Teams |
| SharePoint internal names are fixed at creation | Short, no-space names; spaces become `_x0020_` |
| Breaking list permissions | Caused the Run Sheet Stops rebuild. Only stop inheriting with existing permissions **copied** (`setup_app_permissions.js` does this), so the flow owner and site owners keep access |
| Flow created from Studio's Power Automate pane ("Create from blank") | The app keeps the automatic name (`PowerAppV2->…`) even after renaming, so `<Flow>.Run` shows "'Run' is unknown". Remove from app, then Add flow again once it's named and saved |
| Long pre-filled links fail sign-in (AADSTS90015) | Keep under ~2,250 chars |
| Forms can't submit offline | Online only, or Power Apps offline |
| `npm install` / `pip install` fail (corporate SSL inspection) | Use stdlib Python; Playwright unavailable |
| No poppler / PIL; Read tool can't render PDFs | Extract PDF text with `pypdf`; the declaration scan is image-only |
| `python` on PATH resolves to another project's virtualenv (has `pypdf`, no `python-docx`) | Use stdlib or call that interpreter explicitly |
| Word 16 is scriptable via COM | Use for re-saving .docx |
| Files are not under git | Back up before regenerating (the build scripts overwrite their outputs) |

### Quick reference

```text
Build forms     python build_forms.py <out_dir> [fleet|run|decl]
Build lists     python build_lists.py <out_dir> ["Pre-Trip Checks" "Run Sheets" "Run Sheet Stops" "Driver Declarations"]
Import a form   forms.office.com → New Form → Quick import → .docx → review → Import
Create a list   SharePoint → + New → List → From Excel → pick the template → delete sample row
Email preview   open email-templates/preview.html in a browser
```

### Related folder: `fleet-checklist-org`

`C:\Users\Solomone.Tuilagivou\Documents\GitHub\fleet-checklist-org` is an **older snapshot (19 Oct 2026)**: the same SOP PDF plus first-generation import files. Its Pre-Trip .docx has the original 20-question checkbox layout (one checkbox + comments per section, Driver Declaration, office-use Site Engineer section); its Run Sheet .docx has 197 questions under the old title "Vehicle Run Sheet Checklist" with answer lines. No scripts, lists or flows. Treat it as superseded and don't edit it; this folder is the working copy.

---

## 8. Setting up the Nov 2026 release

The step-by-step setup (SharePoint scripts, flow changes, the submission email flow changes, Studio, testing and what's still waiting on others) is in its own document: **[files/instructions/Setup guide - Nov 2026 release.md](<files/instructions/Setup guide - Nov 2026 release.md>)**.
