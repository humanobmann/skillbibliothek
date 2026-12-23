# Adaptive decision tree, version 2.0

## State first

Parse known fields from the **present** user instruction, referenced assets and immediately relevant context. Do not ask a question whose answer is present. When existing material conflicts, preserve verbatim source, point out the conflict only when it blocks the requested output, and ask one precise question rather than silently changing facts.

## Decision sequence

IF user explicitly requests immediate CREATE and goal/content/format are sufficient => no questionnaire, produce.
ELSE IF user explicitly requests interactive wizard => enter GEFÜHRT regardless of missing count, one question per turn.
ELSE IF document says AUDIT/PLAN ONLY => do not output an image or alter a design.
ELSE ask the highest-impact missing item only, taking a reasonable default for safe creative decisions.

Material blockers:
- Missing source photo when editing an **existing** photo and none is accessible.
- Exact user copy is referenced but absent where exact copy is required.
- Unknown actual target account for an authorized Canva write or a conflict between account/brand scopes.
- Printer specifications needed to claim *print ready* rather than a design draft.
- A real person's identity or official logo when source fidelity is mandatory and no valid original can be obtained.

Non-blockers:
- Aesthetic mood, one of several equally valid compositions, standard digital typography, optional color accents, label choices.
- Canva authentication for a standalone image-only task.
- Citation/credit that the user did not request and the content does not legally require.

## Focused conversation pattern

One question, 2–4 distinct answer choices and free text where relevant. Add 'Auto entscheiden' for nonfactual choices. If helpful indicate 'Schritt n' only if the adaptive flow has a known remaining length. `FERTIG` means produce a short production brief or continue the previously requested CREATE, not publish. Never ask for explicit confirmation of minor creative defaults in a loop.

## Special branches

- 'Kein Text im Bild' -> exact_copy empty, do not invent a headline.
- 'Nur Foto, keine Layoutänderung' -> route to local image edit, no general redesign.
- 'Gleiche Person' -> protect IDENTITY, not merely STYLE; do not substitute.
- 'Gleiches Layout' -> LAYOUT lock; references describe arrangement but cannot grant logo rights.
- 'Keine KI-Artefakte' -> add specific inspection checks and prefer suitable technical typesetting; never guarantee zero artifacts by prompt alone.
- 'Zehn eigene Bilder' -> exact count 10 and appropriate specialist; no montage.
- 'Menschlichkeit Österreich' -> NGO brand namespace, distinct from SPÖ even when it shares Peter Canva account.
- 'Meine private politische Meinung' -> personal visual, no default official party logo.

## Handoff

Return the brief using [intake-contract.json](intake-contract.json), including source/provenance labels, reference roles, and `output.requires_editable_layers`. No secret IDs, unsupported guarantees or invented assets. For each vital unknown leave a `NEEDS_CONFIRMATION` marker and state whether work can proceed. Route to the Director and then a real production tool.
