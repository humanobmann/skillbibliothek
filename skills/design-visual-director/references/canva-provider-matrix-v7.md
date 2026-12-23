# Canva provider and workflow capability matrix, Design & Visual 2.7

> Library note: `canva-design-audit`, `canva-safe-editor`, `canva-batch-producer`, `canva-feedback-operator`, `canva-channel-adapter`, `canva-dev-mcp` and `peter-schuller-brand` ship only with the Design & Visual plugin, not with this library. Use them only when the current host lists them. Otherwise `design-visual-director` handles the stage under the same preview, approval and brand gates; for `canva-dev-mcp`, say that the skill is missing and use the official Canva documentation.

This reference is based on examined public Canva SDK sources, the Canva connector tool contracts available on 2026-11-15 and a second reading of tool contracts and documentation on 2026-12-22. It does **not** grant any tool, right, API scope, Canva plan, active local Dev MCP, or customer-facing Canva app. At runtime inspect actual tool names and schemas; prefer live provider truth over this snapshot.

## Ownership and host routing

| User task | Actual production owner | Boundary |
|---|---|---|
| Read-only design/brand critique | `canva-design-audit` | No mutation; exact colors/fonts may be unavailable |
| Edit an existing design | `canva-safe-editor` | Draft transaction; show preview and get approval before commit |
| Batch from CSV/table | `canva-batch-producer` | Existing design OR Brand Template with validated nonempty schema |
| Implement comment feedback | `canva-feedback-operator` | List available threads; replying is a separate, visible write; resolving is not documented |
| Produce Feed, Story, square variants | `canva-channel-adapter` | Separate resized designs need per-size visual QA |
| General art direction/image-only job | `design-visual-director` | Native generated image if output is an image; Canva for native editable design |
| Personal Peter brand | `peter-schuller-brand` | Canva account `Peter`, exact personal Brand Kit; never SPÖ/NGO marks |
| Local app SDK / CLI / Dev MCP code | `canva-dev-mcp` | Local developer surface is NOT the connected Canva AI Connector |

The Director remains the single overall job owner. Load **only the specialist stage needed**; do not invoke multiple independent full pipelines for the same output. New skill descriptions are intentionally narrow.

## Tool names differ by host: resolve the action, not the spelling

The skills name actions with underscores, as seen on 2026-11-15. Other hosts expose the same or merged actions under other names. Look up the live tool list first, then use the name found there. A missing underscore name alone is no reason to report BLOCKED.

| Action in these skills | Canva documentation | Seen in Claude on 2026-12-22 |
|---|---|---|
| `get_design`, `get_design_pages`, `get_design_content` | `get-design`, `get-design-pages`, `get-design-content` | `read-design` with `filter.fields` |
| `start_editing_transaction` | `start-editing-transaction` | `read-design` with `open_transaction: true` |
| `get_design_thumbnail` | `get-design-thumbnail` | `read-design` with `transaction_id` and the field `thumbnails` |
| `perform_editing_operations` | `perform-editing-operations` | `edit-design-v2`, `finalize: keep_open` |
| `commit_editing_transaction`, `cancel_editing_transaction` | same with hyphens | `edit-design-v2`, `finalize: commit` or `cancel` |
| `autofill_design`, `get_design_dataset`, `copy_design`, `resize_design`, `list_comments` | same with hyphens (`get-design-dataset` is not listed there) | same with hyphens |
| Reply to a comment | `list-replies`, `reply-to-comment` | `list-replies`, `reply-to-comment` |

Rules that hold under every name:

- `edit-design-v2` runs editing code. Follow the `code_guide` returned when the transaction opens; do not guess operations. A commit needs the shown preview and explicit approval. Never set `commit_despite_warnings` without naming the warnings to the user.
- `autofill-design` with `update_in_place: true` overwrites a design and cannot be undone. Keep it `false` for masters and batches.
- `edit-design-v2` additionally offers new text boxes, frames, page backgrounds and `font_ref`. Treat these as available only where this tool is live.
- Documented plan limits: autofill and Brand Template datasets Enterprise, resize and Brand Kits Pro and above, comments all plans. Documented rates per minute: autofill 60, copy, resize and reply 20. An actual provider answer outranks the table.

Source: https://www.canva.dev/docs/mcp/tools/ (read 2026-12-22). The Claude column was read from tool descriptions; no Canva design was opened or changed for it. ChatGPT was not checked again.

## Actions of the connector examined on 2026-11-15

- Metadata/pages/content: `get_design`, `get_design_pages`, `get_design_content` (`richtexts` only).
- Native read-only geometry: `start_editing_transaction`, inspect actual `pages`, `richtexts`, `fills`, then `cancel_editing_transaction`; protect unsaved drafts already awaiting approval.
- Design source data fields: `get_design_dataset` for a normal design; `get_brand_template_dataset` for a true Brand Template; their IDs/types must not be interchanged.
- Separate output creation: `autofill_design` with exactly one source selector; `copy_design`; `resize_design`. New designs stay independently editable **only if their actual native layers are verified**. For an existing design use `update_in_place:false` to protect the master.
- Supported draft edits: `replace_text`, `find_and_replace_text`, `format_text` (size, weight, style, text color, alignment, decoration, line height), `update_fill`, `insert_fill`, `delete_element`, `position_element`, `resize_element`, `update_title`, `update_autofill_field` on supported fixed-page elements. Check responsive restrictions first.
- Image asset handling: a real existing Canva asset ID; upload from a supported authorized URL or platform file reference through the actual upload tool. Verify upload result. Never pass an image URL directly as a `hero_image.asset_id`.
- Reviewer feedback: `list_comments` is available. Replies are documented, but not present in every host. Everyone with access to the design sees a reply, so send one only when the user approved its exact text. No tool to resolve a thread is documented; present that as a manual step.
- Visual preview: `get_design_pages` for saved content; `get_design_thumbnail` for draft transaction page; **every retrieved transaction thumbnail must be displayed to user**. A retrieved URL alone does not equal actual visual inspection.

## Not established by the connector examined on 2026-11-15

- Changing a font family, creating a new editable text box, or programmatically inserting a true Canva Frame through the above editing operations.
- Direct editing of full-page background color or font/theme tokens through the connected Canva editing API.
- Exact Brand Kit hex values, original logo vector geometry and Brand Kit font families from `list_brand_kits` alone.
- Comment replies or resolving comment threads if these operations are absent from the live host.
- Native Canva Brand Template creation from an ordinary Canva design when no corresponding action is present.
- Canva app-in-editor features merely because a Canva Dev MCP skill was installed.
- Complete visual quality or absence of baked-in old photography from Autofill schema evidence.

## Gate order and stop conditions

1. **Identity:** account and Brand Kit match project scope. No fallback to another account after authorization failure.
2. **Source:** exact design or Brand Template exists; field schema is nonempty and typed; no invented IDs.
3. **Create:** independent copy/new Autofill output. Record actual returned IDs/links and count; avoid duplicate writes after ambiguous timeouts.
4. **Inspect:** saved text/schema/page size/native layers, accurate media ID, placement, text rectangles, background image and full render. Test long-copy and user-provided line breaks; counts are an initial profile only.
5. **Correct:** only provider-supported edits; preview and request explicit approval of each previously unseen edit transaction before commit. Record what was saved versus left draft.
6. **Deliver:** original preserved, independent variant links and statuses; publication and additional sharing are separate user actions.

Report separate evidence statuses: `SCHEMA_PASS`, `GEOMETRY_PASS`, `RENDER_PASS`, `SOURCE_PASS`, `APPROVED`, and `SAVED`, each with direct provenance or `NOT_TESTED`; a single global PASS cannot replace these.

## Official upstream evidence and provenance

The following **workflow ideas** were adapted independently from Canva's published sources, not copied wholesale as new plugin skills:

- `canva-sdks/canva-skills`, active `brand-check`, `bulk-create`, `edit-design`, `get-design-feedback`, `implement-feedback`, `resize-for-social-media`: https://github.com/canva-sdks/canva-skills (Apache-2.0, LICENSE)
- `canva-sdks/canva-developer-agent-kit`: https://github.com/canva-sdks/canva-developer-agent-kit (integration choice, future-capability honesty and mock/live distinction)
- Apps SDK starter: https://github.com/canva-sdks/canva-apps-sdk-starter-kit
- Connect API starter: https://github.com/canva-sdks/canva-connect-api-starter-kit
- Official index: https://www.canva.dev/docs/apps/llms.txt

**Corrections relative to upstream patterns as inspected on 2026-11-15:** A source `bulk-create` guide states Canva Enterprise is required, but an authorized live account in this project has already completed `autofill_design` on an ordinary Canva design. This plugin must check live feature entitlement instead of denying by plan name. A source feedback guide refers to comment reply/list-replies operations that were absent from the connector then and are documented and visible in Claude as of 2026-12-22. A source edit guide allows upfront batch approval, but the actual provider requires displaying the transaction preview and explicit approval **before commit**. Current live tool contracts win over older code or repo guidance.

No active MCP connection is registered by this reference, and no extracted sample app/recipe is considered live merely because the repository contains it. Do not copy upstream marketplace manifests or duplicate Canva's own plugin into Design & Visual.
