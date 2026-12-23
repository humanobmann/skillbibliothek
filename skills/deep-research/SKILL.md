---
name: deep-research
description: Conduct evidence-bounded, multi-source web research for current or consequential questions. Use for explicit research requests or content that materially depends on external facts; do not activate for purely local tasks or unsupported browsing.
metadata:
  canonical: true
  provenance: target-rewrite-from-ai-workflows-stack
  profile: research
---

# Deep Research Skill

## Overview

This skill provides a systematic methodology for conducting thorough web research. **Load this skill BEFORE starting any content generation task** to ensure you gather sufficient information from multiple angles, depths, and sources.

## When to Use This Skill

**Load this skill when:**

### Research Questions
- User asks "what is X", "explain X", "research X", "investigate X"
- User wants to understand a concept, technology, or topic in depth
- The question requires current, comprehensive information from multiple sources
- A single web search would be insufficient to answer properly

### Content Generation (Pre-research)
- Creating presentations (PPT/slides)
- Creating frontend designs or UI mockups
- Writing articles, reports, or documentation
- Producing videos or multimedia content
- Content that requires real-world information, examples, or current data

**Do not load this skill when:** the answer can be produced entirely from user-provided text, local repository files, or a deterministic transformation. If browsing is unavailable, stop at the evidence boundary and report the limitation instead of inventing sources.

## Core Principle

**Never generate content based solely on general knowledge.** The quality of your output directly depends on the quality and quantity of research conducted beforehand. A single search query is NEVER enough.

## Research Methodology

### Phase 1: Broad Exploration

Start with broad searches to understand the landscape:

1. **Initial Survey**: Search for the main topic to understand the overall context
2. **Identify Dimensions**: From initial results, identify key subtopics, themes, angles, or aspects that need deeper exploration
3. **Map the Territory**: Note different perspectives, stakeholders, or viewpoints that exist

Example:
```
Topic: "AI in healthcare"
Initial searches:
- "AI healthcare applications [current year]"
- "artificial intelligence medical diagnosis"
- "healthcare AI market trends"

Identified dimensions:
- Diagnostic AI (radiology, pathology)
- Treatment recommendation systems
- Administrative automation
- Patient monitoring
- Regulatory landscape
- Ethical considerations
```

### Phase 2: Deep Dive

For each important dimension identified, conduct targeted research:

1. **Specific Queries**: Search with precise keywords for each subtopic
2. **Multiple Phrasings**: Try different keyword combinations and phrasings
3. **Fetch Full Content**: Use the host's page-reading tool to read important sources in full, not just snippets
4. **Follow References**: When sources mention other important resources, search for those too

Example:
```
Dimension: "Diagnostic AI in radiology"
Targeted searches:
- "AI radiology FDA approved systems"
- "chest X-ray AI detection accuracy"
- "radiology AI clinical trials results"

Then fetch and read:
- Key research papers or summaries
- Industry reports
- Real-world case studies
```

### Phase 3: Diversity & Validation

Ensure comprehensive coverage by seeking diverse information types:

| Information Type | Purpose | Example Searches |
|-----------------|---------|------------------|
| **Facts & Data** | Concrete evidence | "statistics", "data", "numbers", "market size" |
| **Examples & Cases** | Real-world applications | "case study", "example", "implementation" |
| **Expert Opinions** | Authority perspectives | "expert analysis", "interview", "commentary" |
| **Trends & Predictions** | Future direction | "trends [current year]", "forecast", "future of" |
| **Comparisons** | Context and alternatives | "vs", "comparison", "alternatives" |
| **Challenges & Criticisms** | Balanced view | "challenges", "limitations", "criticism" |

### Phase 4: Adversarial synthesis

For contested, political, causal, strategic, or high-impact research, add an adversarial synthesis pass before final conclusions:

1. **Blue case**: assemble the strongest evidence supporting the leading explanation.
2. **Red case**: search deliberately for counterevidence, rival explanations, selection effects, confounders, scope limits, and failed replications.
3. **Purple synthesis**: retain only conclusions that survive both passes and state boundary conditions explicitly.

When the task is specifically about political framing, counternarratives, populist communication, prebunking, or counterframing, hand the verified evidence set to `framing-analysis` rather than recreating its communication model here.

### Phase 5: Synthesis Check

Before proceeding to content generation, verify:

- [ ] Have I searched from at least 3-5 different angles?
- [ ] Have I fetched and read the most important sources in full?
- [ ] Do I have concrete data, examples, and expert perspectives?
- [ ] Have I explored both positive aspects and challenges/limitations?
- [ ] Is my information current and from authoritative sources?
- [ ] Every material claim has a source or is explicitly labelled as inference, uncertainty, or unverified.
- [ ] Conflicting or missing evidence is preserved; never fill gaps with plausible detail.

**If any answer is NO, continue researching before generating content.**

## Search Strategy Tips

### Effective Query Patterns

```
# Be specific with context
❌ "AI trends"
✅ "enterprise AI adoption trends [current year]"

# Include authoritative source hints
"[topic] research paper"
"[topic] McKinsey report"
"[topic] industry analysis"

# Search for specific content types
"[topic] case study"
"[topic] statistics"
"[topic] expert interview"

# Use temporal qualifiers — always use the actual current year
"[topic] [current year]"   # never hardcode a year from memory
"[topic] latest"
"[topic] recent developments"
```

### Temporal Awareness

**Establish today's date before forming ANY search query**, from the host's context or its clock. If neither gives a date, say so and do not guess.

The examples below assume that today is 2026-02-28, a Saturday. Use the right level of precision depending on what the user is asking:

| User intent | Temporal precision needed | Example query |
|---|---|---|
| "today / this morning / just released" | **Month + Day** | `"tech news February 28 2026"` |
| "this week" | **Week range** | `"technology releases week of Feb 24 2026"` |
| "recently / latest / new" | **Month** | `"AI breakthroughs February 2026"` |
| "this year / trends" | **Year** | `"software trends 2026"` |

**Rules:**
- When the user asks about "today" or "just released", use **month + day + year** in your search queries to get same-day results
- Never drop to year-only when day-level precision is needed — `"tech news 2026"` will NOT surface today's news
- Try multiple phrasings: numeric form (`2026-02-28`), written form (`February 28 2026`), and relative terms (`today`, `this week`) across different queries

❌ User asks "what's new in tech today" → searching `"new technology 2026"` → misses today's news
✅ User asks "what's new in tech today" → searching `"new technology February 28 2026"` + `"tech news today Feb 28"` → gets today's results

### When to read the full page

Tool names differ between hosts (`web_fetch`, `open`, a browser). Use whichever is available to read the full content when:
- A search result looks highly relevant and authoritative
- You need detailed information beyond the snippet
- The source contains data, case studies, or expert analysis
- You want to understand the full context of a finding

### Iterative Refinement

Research is iterative. After initial searches:
1. Review what you've learned
2. Identify gaps in your understanding
3. Formulate new, more targeted queries
4. Repeat until you have comprehensive coverage

## Quality Bar

Your research is sufficient when you can confidently answer:
- What are the key facts and data points?
- What are 2-3 concrete real-world examples?
- What do experts say about this topic?
- What are the current trends and future directions?
- What are the challenges or limitations?
- What makes this topic relevant or important now?

## Common Mistakes to Avoid

- ❌ Stopping after 1-2 searches
- ❌ Relying on search snippets without reading full sources
- ❌ Searching only one aspect of a multi-faceted topic
- ❌ Ignoring contradicting viewpoints or challenges
- ❌ Using outdated information when current data exists
- ❌ Starting content generation before research is complete

## Output

After completing research, you should have:
1. A comprehensive understanding of the topic from multiple angles
2. Specific facts, data points, and statistics
3. Real-world examples and case studies
4. Expert perspectives and authoritative sources
5. Current trends and relevant context

## Evidence workspace for long or resumable research

If the host can run Python, `scripts/collector.py` keeps the ledger in `.research/` (standard library, local files only):

```
python scripts/collector.py init --topic "..." --questions "..." "..."
python scripts/collector.py add --topic "..." --sub-q Q1 --url https://... --raw "exact passage" --claim "..." --tier 1 --collector researcher
python scripts/collector.py link --id EVID-0001 --supports EVID-0002
python scripts/collector.py assess --id EVID-0001 --verdict VERIFIED --by reviewer --reason "..."
python scripts/collector.py gap --sub-q Q1 --source "register X" --reason "login required"
python scripts/collector.py question --sub-q Q1 --status ANSWERED
python scripts/collector.py status
python scripts/collector.py report
```

- **Resume:** run `status` first. A second `init` with the same topic continues the plan and only adds new questions; it never overwrites evidence.
- **Roles:** the collecting role cannot assess its own evidence. `VERIFIED` needs supporting evidence from another host, at least one tier 1 or 2 source and no linked contradiction. Different hosts are the minimum, not proof of independence: check whether both repeat the same origin.
- **No access:** record paywalled, blocked or missing sources with `gap`. They appear in the report and never count as evidence.
- Link contradictions with `link --contradicts`. The report lists them, and it does not claim that none exist when none are linked.

Tiers: 1 primary source, 2 established institution or peer-reviewed work, 3 named reporting, 4 anything else.

Only then proceed to content generation. Keep an evidence ledger containing query, source URL, retrieval date, claim supported, and confidence. Do not present search snippets as proof, fabricate citations, or exceed the scope of the collected evidence.
