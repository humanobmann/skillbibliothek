#!/usr/bin/env python3
"""
skills/deep-research/scripts/collector.py

Deterministischer Helfer für persistente Evidenz-Ablage und -Verwaltung
in Langzeit-Recherchen (.research/ Workspace).

Regeln, die das Skript erzwingt:
  - Ein zweites `init` setzt denselben Plan fort und überschreibt nichts.
  - VERIFIED vergibt nur `assess`, durch eine andere Rolle als die sammelnde, und nur mit einem
    stützenden Beleg von einem anderen Host. Verschiedene Hosts sind die Untergrenze, kein Beweis
    für Unabhängigkeit; ob beide auf dieselbe Quelle zurückgehen, prüft die bewertende Person.
  - Verknüpfte Dateien und Ordner im Arbeitsordner werden abgelehnt, und ein Bericht ersetzt weder
    den Plan noch Belege.
  - Nicht erreichbare Quellen werden als Lücke festgehalten und erscheinen im Bericht.
"""

import argparse
import json
import os
import re
import stat
import sys
import tempfile
from datetime import datetime, timezone
from urllib.parse import urlsplit

VERDICTS = ("VERIFIED", "DISPUTED", "UNCONFIRMED", "DEBUNKED")
QUESTION_STATES = ("OPEN", "ANSWERED", "BLOCKED")
EVIDENCE_NAME = re.compile(r"EVID-(\d{4,})\.json")


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def refuse_link(path: str) -> str:
    """Ein Link im Arbeitsordner könnte Lesen und Schreiben an eine fremde Stelle umlenken."""
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return path
    reparse = getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    if stat.S_ISLNK(info.st_mode) or reparse:
        raise ValueError(f"{path} ist eine Verknüpfung und wird nicht verwendet")
    return path


def get_workspace(base_dir: str = ".research") -> str:
    ws = os.path.abspath(base_dir)
    refuse_link(ws)
    refuse_link(os.path.join(ws, "evidence"))
    os.makedirs(os.path.join(ws, "evidence"), exist_ok=True)
    return ws


def read_json(path: str) -> dict:
    with open(refuse_link(path), "r", encoding="utf-8-sig") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: JSON-Objekt erwartet")
    return data


def write_text(path: str, text: str) -> None:
    """Schreibt vollständig oder gar nicht, damit ein Abbruch keine halbe Datei hinterlässt."""
    refuse_link(path)
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=folder, prefix=".tmp-")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text)
        os.replace(temporary, path)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise


def write_json(path: str, data: dict) -> None:
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def plan_file(ws: str) -> str:
    return os.path.join(ws, "plan.json")


def load_plan(ws: str) -> dict:
    return read_json(plan_file(ws)) if os.path.exists(plan_file(ws)) else {}


def load_evidence(ws: str) -> list:
    folder = refuse_link(os.path.join(ws, "evidence"))
    if not os.path.isdir(folder):
        return []
    names = sorted((n for n in os.listdir(folder) if EVIDENCE_NAME.fullmatch(n)),
                   key=lambda n: int(EVIDENCE_NAME.fullmatch(n).group(1)))
    return [read_json(os.path.join(folder, name)) for name in names]


def init_plan(topic: str, questions: list, ws: str):
    if not topic.strip() or not questions or not all(q.strip() for q in questions):
        raise ValueError("Thema und Fragen dürfen nicht leer sein")
    plan = load_plan(ws)
    if plan:
        if plan.get("topic") != topic:
            raise ValueError(f"Arbeitsordner gehört zum Thema '{plan.get('topic')}'. Für ein neues Thema --ws ändern.")
        known = {q["question"] for q in plan.get("sub_questions", [])}
        added = [q for q in dict.fromkeys(questions) if q not in known]
        for question in added:
            plan["sub_questions"].append({"id": f"Q{len(plan['sub_questions']) + 1}", "question": question, "status": "OPEN"})
        if added:
            write_json(plan_file(ws), plan)
        print(f"Bestehender Plan fortgesetzt, {len(added)} neue Frage(n): {plan_file(ws)}")
        return plan
    plan = {
        "topic": topic,
        "created_at": now(),
        "status": "IN_PROGRESS",
        "sub_questions": [{"id": f"Q{i}", "question": q, "status": "OPEN"}
                          for i, q in enumerate(dict.fromkeys(questions), 1)],
        "evidence_count": len(load_evidence(ws)),
    }
    write_json(plan_file(ws), plan)
    print(f"Forschungsplan initialisiert unter {plan_file(ws)}")
    return plan


def check_url(url: str) -> str:
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or re.search(r"\s", url):
        raise ValueError("Quelle braucht eine vollständige http(s)-Adresse")
    if parts.username or parts.password:
        raise ValueError("Adresse enthält Zugangsdaten und wird nicht gespeichert")
    return url


def check_question(plan: dict, sub_q: str) -> None:
    known = {q["id"] for q in plan.get("sub_questions", [])}
    if known and sub_q not in known:
        raise ValueError(f"Frage {sub_q} steht nicht im Plan ({', '.join(sorted(known))})")


def add_evidence(ws: str, topic: str, sub_q: str, url: str, raw: str, claim: str, tier: int = 2,
                 verdict: str = "UNCONFIRMED", collector: str = "collector"):
    check_url(url)
    if not raw.strip() or not claim.strip() or not collector.strip():
        raise ValueError("Fundstelle, Aussage und sammelnde Rolle dürfen nicht leer sein")
    if isinstance(tier, bool) or tier not in (1, 2, 3, 4):
        raise ValueError("Quellenstufe muss 1 bis 4 sein")
    if verdict not in VERDICTS:
        raise ValueError("Status muss einer sein von " + ", ".join(VERDICTS))
    if verdict == "VERIFIED":
        raise ValueError("VERIFIED entsteht erst durch 'assess' mit einem zweiten Beleg, nicht beim Sammeln")
    plan = load_plan(ws)
    if plan and plan.get("topic") != topic:
        raise ValueError(f"Arbeitsordner gehört zum Thema '{plan.get('topic')}'")
    check_question(plan, sub_q)
    items = load_evidence(ws)
    for item in items:
        if (item["source_url"], item["extracted_claim"], item["sub_question"]) == (url, claim, sub_q):
            print(f"Beleg bereits vorhanden: {item['evidence_id']}")
            return item["evidence_id"]

    number = max((int(i["evidence_id"].split("-")[1]) for i in items), default=0) + 1
    ev_id = f"EVID-{number:04d}"
    item_path = os.path.join(ws, "evidence", f"{ev_id}.json")
    if os.path.exists(item_path):
        raise ValueError(f"{item_path} existiert bereits und wird nicht überschrieben")
    write_json(item_path, {
        "evidence_id": ev_id,
        "topic": topic,
        "sub_question": sub_q,
        "source_url": url,
        "retrieval_timestamp": now(),
        "source_tier": tier,
        "raw_snippet": raw,
        "extracted_claim": claim,
        "supporting_evidence_ids": [],
        "contradicting_evidence_ids": [],
        "triangulated": False,
        "verdict": verdict,
        "collected_by": collector,
    })
    if plan:
        plan["evidence_count"] = len(items) + 1
        write_json(plan_file(ws), plan)
    print(f"Evidenz {ev_id} gespeichert: {item_path}")
    return ev_id


def host(item: dict) -> str:
    name = (urlsplit(item["source_url"]).hostname or "").lower()
    return name[4:] if name.startswith("www.") else name


def by_id(ws: str) -> dict:
    return {item["evidence_id"]: item for item in load_evidence(ws)}


def save_item(ws: str, item: dict) -> None:
    write_json(os.path.join(ws, "evidence", f"{item['evidence_id']}.json"), item)


def link_evidence(ws: str, ev_id: str, supports=(), contradicts=()):
    """Verknüpft Belege in beide Richtungen. Neue Verknüpfungen heben eine alte Bewertung auf."""
    items = by_id(ws)
    wanted = [("supporting_evidence_ids", other) for other in supports]
    wanted += [("contradicting_evidence_ids", other) for other in contradicts]
    if not wanted:
        raise ValueError("Mindestens einen Beleg nennen")
    for _, other in [("", ev_id), *wanted]:
        if other not in items:
            raise ValueError(f"Unbekannter Beleg {other}")
    if ev_id in {other for _, other in wanted}:
        raise ValueError("Ein Beleg kann sich nicht selbst stützen oder widerlegen")
    if set(supports) & set(contradicts):
        raise ValueError("Ein Beleg kann nicht zugleich stützen und widersprechen")
    changed = set()
    for field, other in wanted:
        opposite = {"supporting_evidence_ids": "contradicting_evidence_ids"}.get(field, "supporting_evidence_ids")
        for left, right in ((ev_id, other), (other, ev_id)):
            if right in items[left][opposite]:
                raise ValueError(f"{left} und {right} sind bereits gegenteilig verknüpft")
            if right not in items[left][field]:
                items[left][field].append(right)
                changed.add(left)
    for name in sorted(changed):
        if items[name]["verdict"] == "VERIFIED":
            items[name].update(verdict="UNCONFIRMED", triangulated=False)
            items[name].pop("assessment", None)
        save_item(ws, items[name])
    print(f"{ev_id}: {len(changed)} Beleg(e) aktualisiert")


def assess_evidence(ws: str, ev_id: str, verdict: str, assessor: str, reason: str):
    items = by_id(ws)
    if ev_id not in items:
        raise ValueError(f"Unbekannter Beleg {ev_id}")
    if verdict not in VERDICTS or not assessor.strip() or not reason.strip():
        raise ValueError("Gültiger Status, bewertende Rolle und Begründung sind nötig")
    item = items[ev_id]
    if assessor.strip().casefold() == item.get("collected_by", "collector").strip().casefold():
        raise ValueError("Wer den Beleg gesammelt hat, darf ihn nicht selbst bewerten")
    supporting = [items[i] for i in item["supporting_evidence_ids"] if i in items]
    independent = {host(other) for other in supporting} - {host(item)}
    if verdict == "VERIFIED":
        if not independent:
            raise ValueError("VERIFIED braucht einen stützenden Beleg von einem anderen Host")
        if item["contradicting_evidence_ids"]:
            raise ValueError("Es gibt widersprechende Belege; Status DISPUTED verwenden oder den Widerspruch auflösen")
        if min(e["source_tier"] for e in [item, *supporting]) > 2:
            raise ValueError("VERIFIED braucht mindestens eine Quelle der Stufe 1 oder 2")
    item["verdict"], item["triangulated"] = verdict, bool(independent)
    item["assessment"] = {"by": assessor, "reason": reason, "at": now()}
    save_item(ws, item)
    print(f"{ev_id}: {verdict}")


def add_gap(ws: str, sub_q: str, source: str, reason: str):
    """Hält eine Quelle fest, die nicht zugänglich war. Sie zählt nie als Beleg."""
    plan = load_plan(ws)
    if not plan:
        raise ValueError("Zuerst 'init' ausführen")
    check_question(plan, sub_q)
    if not source.strip() or not reason.strip():
        raise ValueError("Quelle und Grund angeben")
    gap = {"sub_question": sub_q, "source": source, "reason": reason}
    gaps = plan.setdefault("gaps", [])
    if gap not in [{k: g[k] for k in gap} for g in gaps]:
        gaps.append({**gap, "recorded_at": now()})
        write_json(plan_file(ws), plan)
    print(f"{len(gaps)} Lücke(n) erfasst")


def set_question(ws: str, sub_q: str, status: str):
    plan = load_plan(ws)
    if not plan:
        raise ValueError("Zuerst 'init' ausführen")
    check_question(plan, sub_q)
    if status not in QUESTION_STATES:
        raise ValueError("Status muss einer sein von " + ", ".join(QUESTION_STATES))
    if status == "ANSWERED" and not any(i["sub_question"] == sub_q for i in load_evidence(ws)):
        raise ValueError(f"{sub_q} hat noch keinen Beleg")
    for question in plan["sub_questions"]:
        if question["id"] == sub_q:
            question["status"] = status
    write_json(plan_file(ws), plan)
    print(f"{sub_q}: {status}")


def status(ws: str) -> dict:
    """Stand für die Wiederaufnahme: was offen ist und womit es weitergeht."""
    plan, items = load_plan(ws), load_evidence(ws)
    questions = plan.get("sub_questions", [])
    with_evidence = {item["sub_question"] for item in items}
    return {
        "topic": plan.get("topic"),
        "evidence": len(items),
        "open_questions": [q["id"] for q in questions if q["status"] != "ANSWERED"],
        "questions_without_evidence": [q["id"] for q in questions if q["id"] not in with_evidence],
        "not_assessed": [i["evidence_id"] for i in items if "assessment" not in i],
        "contradicted": [i["evidence_id"] for i in items if i["contradicting_evidence_ids"]],
        "gaps": len(plan.get("gaps", [])),
    }


def list_evidence(ws: str):
    items = load_evidence(ws)
    print(f"Gesamt: {len(items)} Belege gefunden.")
    for it in items:
        claim = it["extracted_claim"]
        claim = claim if len(claim) <= 70 else claim[:70] + "..."
        print(f"  [{it['evidence_id']}] (Tier {it['source_tier']}, {it['verdict']}) {claim} -> {it['source_url']}")
    return items


def cell(text) -> str:
    """Text fremder Seiten darf weder die Tabelle noch die Formatierung des Berichts verändern."""
    text = re.sub(r"\s+", " ", str(text)).strip()
    return re.sub(r"([\\|`<>\[\]])", r"\\\1", text)


def check_report_path(ws: str, out_file: str) -> None:
    target = os.path.normcase(os.path.realpath(out_file))
    evidence = os.path.normcase(os.path.realpath(os.path.join(ws, "evidence")))
    if target in (os.path.normcase(os.path.realpath(plan_file(ws))), evidence) or target.startswith(evidence + os.sep):
        raise ValueError("Der Bericht darf weder den Plan noch Belege ersetzen")


def generate_report(ws: str, out_file: str):
    check_report_path(ws, out_file)
    items, plan = load_evidence(ws), load_plan(ws)
    known = {item["evidence_id"]: item for item in items}
    lines = [f"# Evidenzbasierter Abschlussbericht: {cell(plan.get('topic', 'Recherche'))}", "",
             f"Erstellt am: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}", "",
             "## 1. Forschungsfragen & Untersuchungsplan", ""]
    lines += [f"- **{q['id']}**: {cell(q['question'])} ({q['status']})" for q in plan.get("sub_questions", [])]
    lines += ["", "## 2. Evidenz-Register", "", "| ID | Tier | Sachbehauptung | Quelle | Status |", "|---|---:|---|---|---|"]
    for it in items:
        url = it["source_url"].replace("|", "%7C").replace("<", "%3C").replace(">", "%3E")
        lines.append(f"| `{it['evidence_id']}` | {it['source_tier']} | {cell(it['extracted_claim'])} | <{url}> | `{it['verdict']}` |")
    lines += ["", "## 3. Offene Fragen & Limitationen", ""]

    notes, seen = [], set()
    for it in items:
        for other in it["contradicting_evidence_ids"]:
            pair = frozenset((it["evidence_id"], other))
            if other in known and pair not in seen:
                seen.add(pair)
                notes.append(f"- Widerspruch zwischen `{it['evidence_id']}` und `{other}`: "
                             f"{cell(it['extracted_claim'])} / {cell(known[other]['extracted_claim'])}")
    state = status(ws)
    if state["open_questions"]:
        notes.append("- Nicht abgeschlossene Fragen: " + ", ".join(state["open_questions"]))
    if state["questions_without_evidence"]:
        notes.append("- Fragen ohne Beleg: " + ", ".join(state["questions_without_evidence"]))
    if state["not_assessed"]:
        notes.append("- Noch nicht unabhängig bewertet: " + ", ".join(state["not_assessed"]))
    notes += [f"- Nicht zugänglich ({g['sub_question']}): {cell(g['source'])}. Grund: {cell(g['reason'])}"
              for g in plan.get("gaps", [])]
    if not seen:
        notes.append("- Im Register ist kein Widerspruch verknüpft. Das belegt nicht, dass es keinen gibt.")
    write_text(out_file, "\n".join(lines + notes) + "\n")
    print(f"Bericht generiert unter {out_file}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Deep Research Evidence Collector")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Plan anlegen oder denselben Plan fortsetzen")
    p_init.add_argument("--topic", required=True)
    p_init.add_argument("--questions", nargs="+", required=True)

    p_add = sub.add_parser("add", help="Beleg ablegen")
    p_add.add_argument("--topic", required=True)
    p_add.add_argument("--sub-q", required=True)
    p_add.add_argument("--url", required=True)
    p_add.add_argument("--raw", required=True)
    p_add.add_argument("--claim", required=True)
    p_add.add_argument("--tier", type=int, default=2)
    p_add.add_argument("--verdict", default="UNCONFIRMED")
    p_add.add_argument("--collector", default="collector", help="Sammelnde Rolle")

    p_link = sub.add_parser("link", help="Belege als stützend oder widersprechend verknüpfen")
    p_link.add_argument("--id", required=True)
    p_link.add_argument("--supports", nargs="+", default=[])
    p_link.add_argument("--contradicts", nargs="+", default=[])

    p_assess = sub.add_parser("assess", help="Beleg bewerten (andere Rolle als beim Sammeln)")
    p_assess.add_argument("--id", required=True)
    p_assess.add_argument("--verdict", required=True, choices=VERDICTS)
    p_assess.add_argument("--by", required=True)
    p_assess.add_argument("--reason", required=True)

    p_gap = sub.add_parser("gap", help="Nicht zugängliche Quelle festhalten")
    p_gap.add_argument("--sub-q", required=True)
    p_gap.add_argument("--source", required=True)
    p_gap.add_argument("--reason", required=True)

    p_question = sub.add_parser("question", help="Status einer Teilfrage setzen")
    p_question.add_argument("--sub-q", required=True)
    p_question.add_argument("--status", required=True, choices=QUESTION_STATES)

    sub.add_parser("status", help="Stand für die Wiederaufnahme als JSON")
    sub.add_parser("list")
    p_rep = sub.add_parser("report")
    p_rep.add_argument("--out", default=None, help="Standard: REPORT.md im Arbeitsordner")
    for command in sub.choices.values():
        command.add_argument("--ws", default=".research")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        if args.command not in ("init", "add") and not os.path.isdir(args.ws):
            raise ValueError(f"Kein Arbeitsordner unter {args.ws}")
        ws = get_workspace(args.ws)
        if args.command == "init":
            init_plan(args.topic, args.questions, ws)
        elif args.command == "add":
            add_evidence(ws, args.topic, args.sub_q, args.url, args.raw, args.claim, args.tier, args.verdict, args.collector)
        elif args.command == "link":
            link_evidence(ws, args.id, args.supports, args.contradicts)
        elif args.command == "assess":
            assess_evidence(ws, args.id, args.verdict, args.by, args.reason)
        elif args.command == "gap":
            add_gap(ws, args.sub_q, args.source, args.reason)
        elif args.command == "question":
            set_question(ws, args.sub_q, args.status)
        elif args.command == "status":
            print(json.dumps(status(ws), indent=2, ensure_ascii=False))
        elif args.command == "list":
            list_evidence(ws)
        else:
            generate_report(ws, args.out or os.path.join(ws, "REPORT.md"))
    except (OSError, ValueError, KeyError) as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
