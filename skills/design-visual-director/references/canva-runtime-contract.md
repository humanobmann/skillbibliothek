# Canva runtime contract 2.5

Read for native four-field Peter personal editorial production and its QA.
This document orchestrates existing provider tools; it does not add APIs or
change Canva, host permissions, plan entitlements or model capabilities.

## Single entry and scoped state

The Director owns the production contract. Load the router only for uncertain
ownership, the personal brand skill only for Peter's personal brand, the curator
only for style selection, and guided briefing only for material missing choices.
Ten editable Canva designs remain a Canva job. The ten-raster specialists keep
their existing image-only contract. Never run both full pipelines for one output.

Resolve account by live connection name and Brand Kit by actual live ID/name.
Official SPÖ/Laimer/Sektion VII uses SPÖ; personal Peter uses Peter plus
Peter Schuller; NGO uses Peter plus Menschlichkeit Österreich. Never transfer
credentials or silently cross accounts. Missing intended access means BLOCKED.
Keep design IDs, media IDs, link IDs and private registries out of this package.

## Read, copy, populate, inspect

1. Read existing source metadata and `get_design_dataset`. A Canva design is
   not automatically a Brand Template. Reject empty/wrongly typed datasets.
2. For this pilot require `headline:text`, `subheadline:text`,
   `supporting_text:text`, `hero_image:image`. Other masters use their real
   schemas rather than inheriting these labels by assumption.
3. Use `autofill_design` with exactly one source selector and
   `update_in_place:false` for a new populated copy, or `copy_design` then edit.
   Never overwrite a master. Record returned actual IDs and edit URLs.
4. All four values must be intentional. Empty optional copy is a string;
   missing keys must not accidentally preserve old content. Validate payload
   types and asset readback before invoking Autofill.
5. Open the result in a transaction. Bind current native element IDs from this
   response, not from the source: copies change IDs. Read the page dimensions,
   exact text, media ID, editable flag and current bounding boxes.
6. Inspect the page background and every visible image. A previous full-page
   raster may contain the old photograph even when hero_image changes. On a
   separate copy replace it with a verified neutral surface, preserving native
   text. Never remove or redraw an original logo to solve a background problem.
7. Check actual rendering and crop, not merely text/schema metadata. Show every
   explicitly requested transaction thumbnail to the user. Preview approval is
   required before `commit_editing_transaction`; generic AUTO/continue is not
   proof of approval of a new unseen preview. Record the exact approved draft.
8. After commit re-read saved page, dataset and native layers. A draft preview
   is not a saved master. Return real edit links and state separately.

## Short and long copy

Counts select starting typography; they do not certify fit. Keep exact copy.

| Pilot content | Starting limit | Starting profile |
| --- | --- | --- |
| headline | 1 to 48 characters, no forced newline | current large headline |
| headline | 49 to 160 characters or forced newline | 64 px starting size |
| subheadline | up to 70 characters | 36 px starting size |
| supporting_text | up to 180 characters | 26 px starting size |

These are conservative internal pilot thresholds, not official Canva limits.
Do not silently truncate, summarize or shrink below readable size. For overlong
copy use another page/profile or request permission to shorten locked text.
New fonts, widths, upper-case transforms and unusually long words require fresh
measurement even inside these counts. Emoji, explicit line breaks and unbroken
strings can fail earlier.

The observed pilot page is 1080 x 1350. Working starting positions: headline
x86/y126/w906; subheadline x86/y380/w892; supporting x86/y510/w880;
hero x86/y640/w908/h560. A decorative divider may be at y460/h18. These are
layout proposals, not immutable master geometry. Measure after every fill.

Require at least 24 px vertical separation between consecutive content boxes.
Headline bottom +24 must be at most subheadline top; subheadline bottom +24
must be at most supporting top; supporting bottom +24 must be at most hero top.
Also inspect divider clearance and glyph ascenders/descenders in the rendering.
Critical content stays within x80..1000 and y108..1242 as conservative house
guidance; decorative backgrounds may bleed. If measurements fail, adjust size,
width or spacing and re-read, then re-render. Never mark fit from count alone.

Known regression: 129-character headline at the source large size measured
y126/h674.3928, overlapping subheadline at y465, supporting at y638 and hero
at y760. The same copy at 64 px measured h200.6087 in the draft. Save/readback
and a new population test remain necessary before accepting a reusable master.

## Motif variation and file handoff

Keep layout identity separate from motif identity. Reuse an authorized motif
when requested or semantically appropriate; a different brief must select a
different suitable motif rather than always carrying the source image forward.
Record subject, provenance, returned Canva asset ID and crop review per output.
Never invent image IDs, sources, documentary claims or uploader results.

Native generation owns new illustrative images. If its actual output provides a
local file and `upload_asset_from_url` exposes `asset_file`, pass that exact path
and the intended account. This file handoff was exercised successfully on
2026-11-15. Read upload success and the returned asset ID, then populate or
update the intended media element. Upload alone does not place the asset.
If only data content is exposed and no supported file bridge exists, report
BLOCKED for automated placement; use an authorized user upload route. Do not
invent a public image URL or publish a private file just to make it retrievable.
Any HTTPS fallback must be a real authorized accessible image URL.

Keep originals and logos unchanged. New AI scenes are illustrative symbol
images, not proof of an event, location, person, quotation or official document.

## Offline gate and failure handling

Run `python scripts/canva_preflight.py record.json` for the pilot. Stage
`populate` validates scoped schema/payload. Stage `review` also needs the raw
provider snapshot, field-to-native-element `bindings`, separate verified neutral
background IDs and a recorded visual review. `verified_asset_ids` comes from
actual uploads/asset reads. This checker validates reported evidence only,
not its authenticity, access rights or visual truth. Never label its PASS as a
live test or human approval. Existing `validate_design_job.py` remains supported.

On missing permission, stop only that provider stage and preserve the draft.
Do not probe another account as a bypass. On async job return poll only real
job IDs through the documented status tool; do not call creation again merely
because status is pending. On an uncertain write inspect state before retrying.
Cancel read-only transactions when finished; keep deliberately pending approval
transactions with their real draft link and status. Do not automatically post,
make public, share to new audiences or describe an unpreflighted PDF as print-ready.

Use PASS, FAIL, BLOCKED and NOT_TESTED per test, with evidence and scope.
Report structural checks, live provider tests, saved release verification,
host automatic activation and human visual approval separately.
