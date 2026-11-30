# Sustainability and scaling

How the Fleet Checklist app will hold up over time, mainly because of the photo uploads, and what to do about it. Written 30 Nov 2026. The figures are estimates: replace them with real numbers after the first full week of use (see "Measure it" below).

## Summary

The app's structure is sound for a fleet of about 33 trucks, and it uses standard licences only. The part that needs managing is **photos**: storage in SharePoint and the number of flow runs. Act on items 1 to 3 below within the first month or two of real use.

## Photos: the main pressure point

**Rough volume**

| Source | Per day (estimate) |
|---|---|
| Checklists: about 25 to 30 photos each (licence, odometer, accessories, tyres, profiles) × 33 trucks | 800 to 1,000 photos |
| Run sheets: one photo per invoice, around 70 stops per run | several hundred photos |
| Size at 0.3 to 1.5 MB per photo | about 0.5 to 1 GB a day, roughly 150 to 300 GB a year |

**What it affects**

1. **SharePoint storage.** The Fleet Photos library uses the organisation's shared SharePoint storage (about 1 TB plus 10 GB per licence). A few hundred GB a year from one app is significant. This is the biggest long-term issue.
2. **Power Automate daily limits.** Each photo is one SaveFleetPhotos run of about 3 to 4 actions, counted against the **flow owner's** daily allowance (a few thousand actions a day on a standard licence). With 1,000+ photos a day plus the other flows, runs can be throttled: slowed down or queued. All of it currently counts against one personal account.
3. **The library itself.** SharePoint holds millions of files, but views and lookups slow down past 5,000 items unless they filter on indexed columns. RunKey and RecordID are indexed (scripts/create_runsheet_v2_columns.js). The library will pass 5,000 photos within about a week. All photos go into one folder, which makes browsing slow.
4. **The phones.** Photos are kept on the phone until they upload. On low-storage phones (for example the Samsung A04s used in testing) this slows the phone down.

## Recommendations, most impactful first

1. **Agree a retention period.** For example, keep photos 12 months, or whatever compliance requires. Then apply a SharePoint retention policy (IT) or a monthly clean-up flow. This alone caps storage.
2. **Take fewer photos per checklist.** Ask Krish whether the 18 accessory photos are needed every day, or weekly, or only when an item is answered No. The cheapest saving: it could halve the volume.
3. **Run the flows under the service account** (System.Application), as already planned. This moves the load off a personal daily allowance and stops the flows depending on one person.
4. **Save photos into a folder per month**, for example `Fleet Photos/2026-12`. A one-line change to the Create file folder in SaveFleetPhotos. Keeps folders browsable and makes archiving simple.
5. **Make photos smaller.** Test a lower camera resolution. Invoice photos must stay readable, but don't need full resolution.
6. **Make failed uploads visible and recoverable.** Add a "Respond to a PowerApp or flow" step at the end of SaveFleetPhotos, so a failed upload stays queued on the phone instead of being lost, and add a failure alert to every flow.

## Measure it

After the first full week of real use:

- **Storage:** Fleet Operations site → Site settings → Storage metrics → Fleet Photos (size and number of files).
- **Flow volume:** SaveFleetPhotos → run history (runs per day), and the Power Platform admin centre analytics if available.
- **Photo size:** open a few files in Fleet Photos and check their size.

Update the estimates in this file with the real figures.

## Everything else

- **Lists** (checklists, run sheets, stops): a few hundred rows a day is fine for years, as long as screens and flows filter on indexed columns, which they mostly do.
- **Licensing:** no premium connectors, so no extra cost as usage grows.
- **Maintainability:** the docs, the screen generators and CLAUDE.md rules are a strong base. The risks are one developer, screens pasted into Studio by hand, and no test environment: every change goes straight to live users. A separate test copy of the app and its lists would catch problems before drivers see them.

## Decisions needed

| Decision | Who |
|---|---|
| Photo retention period | Krish / compliance, then IT to apply |
| Daily vs weekly accessory photos | Krish |
| Service account for the flows | IT (System.Application, with the new shared mailbox) |
| Storage headroom for Fleet Photos | IT |
