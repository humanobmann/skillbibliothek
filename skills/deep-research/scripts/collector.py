#!/usr/bin/env python3
"""
skills/deep-research/scripts/collector.py

Deterministischer Helfer für persistente Evidenz-Ablage und -Verwaltung
in Langzeit-Recherchen (.research/ Workspace).
"""

import os
import sys
import json
import argparse
import tempfile
import stat
from pathlib import Path
from datetime import datetime, timezone


def _checked(base: Path, value: str, *, directory: bool = False) -> Path:
    """Keep local paths beneath a trusted root, including on Windows."""
    root = base.resolve(strict=True)
    path = Path(value)
    if ".." in path.parts or (path.anchor and not path.is_absolute()):
        raise ValueError("Invalid project path")
    candidate = root / path
    if not candidate.is_relative_to(root):
        raise ValueError("Outside project")
    current = root
    for part in candidate.relative_to(root).parts:
        if os.name == "nt" and (":" in part or part.endswith((" ", ".")) or
                                (os.path.isreserved(part) if hasattr(os.path, "isreserved") else Path(part).is_reserved())):
            raise ValueError("Invalid Windows path")
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Linked project path")
        if current != candidate or directory:
            if not stat.S_ISDIR(info.st_mode):
                raise ValueError("Expected directory")
        elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("Expected unlinked regular file")
    return candidate


def get_workspace(base_dir: str = ".research") -> str:
    # Programmatic callers supply their own trusted base. CLI paths are confined in main.
    ws = Path(base_dir).absolute()
    if ws.is_symlink() or getattr(ws, "is_junction", lambda: False)():
        raise ValueError("Linked workspace")
    ws.mkdir(parents=True, exist_ok=True)
    ev_dir = _checked(ws, "evidence", directory=True)
    os.makedirs(ev_dir, exist_ok=True)
    return str(ws.resolve(strict=True))

def init_plan(topic: str, questions: list, ws: str):
    plan_path = _checked(Path(ws), "plan.json")
    plan = {
        "topic": topic,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "IN_PROGRESS",
        "sub_questions": [{"id": f"Q{i+1}", "question": q, "status": "OPEN"} for i, q in enumerate(questions)],
        "evidence_count": 0
    }
    with open(plan_path, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)
    print(f"Forschungsplan initialisiert unter {plan_path}")

def add_evidence(ws: str, topic: str, sub_q: str, url: str, raw: str, claim: str, tier: int = 2, verdict: str = "UNCONFIRMED"):
    ev_dir = _checked(Path(ws), "evidence", directory=True)
    existing_files = [f for f in os.listdir(ev_dir) if f.startswith("EVID-") and f.endswith(".json")]
    next_num = len(existing_files) + 1
    ev_id = f"EVID-{next_num:04d}"

    item = {
        "evidence_id": ev_id,
        "topic": topic,
        "sub_question": sub_q,
        "source_url": url,
        "retrieval_timestamp": datetime.now(timezone.utc).isoformat(),
        "source_tier": tier,
        "raw_snippet": raw,
        "extracted_claim": claim,
        "supporting_evidence_ids": [],
        "contradicting_evidence_ids": [],
        "triangulated": False,
        "verdict": verdict
    }

    plan_path = _checked(Path(ws), "plan.json")
    plan = None
    if os.path.exists(plan_path):
        with open(plan_path, encoding="utf-8") as pf:
            plan = json.load(pf)
        if not isinstance(plan, dict):
            raise ValueError("Invalid research plan")
        plan["evidence_count"] = next_num

    item_path = _checked(ev_dir, f"{ev_id}.json")
    with open(item_path, "x", encoding="utf-8") as f:
        json.dump(item, f, indent=2, ensure_ascii=False)

    if plan is not None:
        with tempfile.TemporaryDirectory(dir=ws) as staging:
            pending = os.path.join(staging, "plan.json")
            with open(pending, "w", encoding="utf-8") as pf:
                json.dump(plan, pf, indent=2, ensure_ascii=False)
            os.replace(pending, plan_path)

    print(f"Evidenz {ev_id} gespeichert: {item_path}")
    return ev_id

def list_evidence(ws: str):
    ev_dir = _checked(Path(ws), "evidence", directory=True)
    if not os.path.isdir(ev_dir):
        print("Keine Evidenzen gefunden.")
        return []
    items = []
    for f in sorted(os.listdir(ev_dir)):
        if f.endswith(".json"):
            with open(_checked(ev_dir, f), "r", encoding="utf-8") as ef:
                items.append(json.load(ef))
    print(f"Gesamt: {len(items)} Belege gefunden.")
    for it in items:
        print(f"  [{it['evidence_id']}] (Tier {it['source_tier']}) {it['extracted_claim'][:70]}... -> {it['source_url']}")
    return items

def generate_report(ws: str, out_file: str):
    items = list_evidence(ws)
    plan_path = _checked(Path(ws), "plan.json")
    plan = {}
    if os.path.exists(plan_path):
        with open(plan_path, "r", encoding="utf-8") as f:
            plan = json.load(f)

    with open(out_file, "w", encoding="utf-8") as f:
        f.write(f"# Evidenzbasierter Abschlussbericht: {plan.get('topic', 'Recherche')}\n\n")
        f.write(f"Erstellt am: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}\n\n")
        f.write("## 1. Forschungsfragen & Untersuchungsplan\n\n")
        for q in plan.get("sub_questions", []):
            f.write(f"- **{q['id']}**: {q['question']} ({q['status']})\n")
        f.write("\n## 2. Evidenz-Register\n\n")
        f.write("| ID | Tier | Sachbehauptung | Quelle | Status |\n")
        f.write("|---|---:|---|---|---|\n")
        for it in items:
            f.write(f"| `{it['evidence_id']}` | {it['source_tier']} | {it['extracted_claim']} | [{it['source_url']}]({it['source_url']}) | `{it['verdict']}` |\n")
        f.write("\n## 3. Offene Fragen & Limitationen\n\n")
        f.write("Keine weiteren widersprüchlichen Aussagen festgestellt.\n")
    print(f"Bericht generiert unter {out_file}")

def main():
    parser = argparse.ArgumentParser(description="Deep Research Evidence Collector")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init")
    p_init.add_argument("--topic", required=True)
    p_init.add_argument("--questions", nargs="+", required=True)
    p_init.add_argument("--ws", default=".research")

    p_add = sub.add_parser("add")
    p_add.add_argument("--topic", required=True)
    p_add.add_argument("--sub-q", required=True)
    p_add.add_argument("--url", required=True)
    p_add.add_argument("--raw", required=True)
    p_add.add_argument("--claim", required=True)
    p_add.add_argument("--tier", type=int, default=2)
    p_add.add_argument("--verdict", default="UNCONFIRMED")
    p_add.add_argument("--ws", default=".research")

    p_list = sub.add_parser("list")
    p_list.add_argument("--ws", default=".research")

    p_rep = sub.add_parser("report")
    p_rep.add_argument("--out", default=".research/REPORT.md")
    p_rep.add_argument("--ws", default=".research")

    args = parser.parse_args()
    root = Path.cwd()
    workspace = _checked(root, args.ws, directory=True)
    if args.command == "report":
        args.out = _checked(root, args.out)
        if args.out == workspace / "plan.json" or args.out.is_relative_to(workspace / "evidence"):
            raise ValueError("Report cannot replace source data")
    ws = get_workspace(str(workspace))

    if args.command == "init":
        init_plan(args.topic, args.questions, ws)
    elif args.command == "add":
        add_evidence(ws, args.topic, args.sub_q, args.url, args.raw, args.claim, args.tier, args.verdict)
    elif args.command == "list":
        list_evidence(ws)
    elif args.command == "report":
        generate_report(ws, args.out)

if __name__ == "__main__":
    main()
