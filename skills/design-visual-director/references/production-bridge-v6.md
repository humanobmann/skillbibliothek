# Production contract 6.0: briefs, proofs and release

## Brief handoff

Only documented values are authoritative. Pass between guided interview, Director and providers: intent, action_mode, context_scope, target_account when applicable, message, verbatim locked_copy, references with roles, assets and permissions, allowed_edit_regions, output_kind, dimensions, format, style, source references, acceptance tests and approval stage. Preserve a source field `USER`, `SOURCE`, `AUTO`, `ASSUMED` or `UNVERIFIED`. Do not serialize credentials, personal OAuth link IDs or sensitive original photos into a public skill package.

## Material decision matrix

| Result | Primary method | Minimum proof |
|---|---|---|
| Standalone photographic/editorial image | Real native image generation/edit | Actual image, visual check, pixel dimensions if accessible |
| Existing source photo, surgical correction | Edit with narrow changed area, masking only with real facility | Before/after visual comparison; never claim identical pixels without difference evidence |
| Editable Canva design | Original design copy and native elements | Real design ID/link, content-layer inspection, preview |
| Sourced chart | Measured source data and controlled layout/chart | Source ledger, calculations, plotted values and axis inspection |
| Multi-page print | Page-layout and PDF preflight | Real PDF, rendered pages, metadata and printer profile if required |
| Digital UI | Figma/frontend specialist | Responsive rendered implementation and keyboard/accessibility tests |

## Evidence schema v2

`schema_version: "2.0"` in job.json opts into strict metadata validation. A final deliverable must name the result, human reviewer approval reference, and a `qa_evidence.checks` mapping. Each required check has `result: PASS`, a nonempty `method`, and a nonempty `artifact_ref`, `source_ref` or `record_ref` pointing to the actual inspection record. No generated or free-text placeholder is sufficient in the workflow. The local validator only tests shape/presence, not whether those references exist or checks really happened.

Base final checks: text_exact_checked, dimensions_checked, brand_checked, safe_area_checked and render_checked. Add real-person identity, factual-source, native editability, experimental conversion and print-preflight gates when relevant. In a purely nonbranded design, the brand check means verifying **absence** of unauthorized branding. Do not falsely demand a Canva account for image_only output.

## Release states

- PLANNED: concept, no file generated.
- DRAFT: file produced, some checks incomplete.
- REVIEWED: actual output visually and technically inspected.
- UNVERIFIED: essential inspection impossible or evidence absent.
- BLOCKED: known critical issue, cannot release.
- APPROVED FOR INTENDED USE: applicable checks passed and the actual user approval was recorded for the stated use; not permission to auto-publish.

Avoid casual labels such as 100% perfect, 8K, vector, fully editable or PDF/X if not measured and confirmed. Re-run checks after any edit that can affect their result. Record what is measured, what is user asserted, and what remains unknown.

## Failure decision

Do not retry a failing prompt indefinitely. Two materially different attempts is a practical default, not a hard cap. If generated type or logos remain wrong, switch to native editable text and original assets when permitted. If only a specialized 10-image skill owns the task, respect its separate no-tool-switching contract and report a blocked slot instead.
