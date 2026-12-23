---
name: social-content-engine
description: "Entwirf und betreibe ein wiederverwendbares Social-Content-System über mehrere Plattformen: Themenfelder, Formate, Ideenaufnahme, Produktion, Repurposing, Redaktionsplanung, Experimente, KPI und Governance. Verwenden für Content-Strategie und wiederkehrende Produktion, nicht für die Optimierung eines einzelnen Posts. Für einzelne Plattforminhalte an die vorhandenen Facebook-, Instagram-, TikTok-, YouTube- oder LinkedIn-Skills delegieren."
---

# Social Content Engine

## Auftrag

Baue ein Content-Betriebssystem, kein loses Ideenboard.

## Workflow

1. Kommunikationsziel, Adressaten, Plattformen, Stimme, Ressourcen, Frequenz und Grenzen festlegen.
2. Themenfelder und wiederkehrende Content-Jobs definieren.
3. Ein kleines Portfolio wiederholbarer Formate und Serien aufbauen.
4. Prozess definieren: Idee → Briefing → Recherche/Faktencheck → Produktion → Review → plattformspezifische Anpassung → Freigabe → Veröffentlichung → Messung → Archiv.
5. Ein Quellasset nur dann repurposen, wenn die Aussage erhalten bleibt und das Zielformat neu aufgebaut wird; nicht mechanisch kürzen.
6. Video-Skripte mit Hook, Kontext, Wert/Tension, Proof, Payoff und visuellen Beats strukturieren; keine unbelegten Open Loops.
7. Experimente mit Hypothese, Variable, Metrik, Guardrail, Dauer und Entscheidungsregel führen.
8. KPI nach Ziel und Plattform trennen; keine Reichweitengarantien.
9. Rechte, Quellen, politische Integrität und Freigaben als Governance-Gates führen.

## Routing

- Facebook Einzelpost → `facebook-text-optimizer`
- Instagram Caption/Hashtags → `instagram-text-optimizer` / `instagram-hashtag-research`
- TikTok → `tiktok-content-optimizer`
- YouTube → `youtube-content-optimizer`
- LinkedIn → `linkedin-content-optimizer`
- Ranking/Discovery plattformübergreifend → `social-platform-algorithm-core`
- persönliche Stimme → `peter-schuller-schreibstil`
- politische Absenderrolle → zuständiger Politik-Skill

Vor der Freigabe mehrerer Beiträge `scripts/check_post.py` aus `social-platform-algorithm-core` ausführen, sofern Skripte laufen können. Sonst dieselben Punkte von Hand prüfen und das sagen.

## Ausgabe

- Strategie und Content-Jobs
- Format-/Serienbibliothek
- Workflow und Rollen
- Redaktionssystem
- Repurposing-Matrix
- Experiment-Backlog
- KPI-Baum
- Governance/Stop-Regeln
- optionaler 30-Tage-Startplan

Keine individualisierte politische Persuasionsoptimierung oder Profilierung.
