# Claude Battle: Opus 4.6 vs Opus 4.7 for Product Managers

A head-to-head benchmark of Claude Opus 4.6 and Opus 4.7 on 5 core PM tasks, with Claude-as-judge quality scoring.

Built by [Hamza Farooq](https://www.linkedin.com/in/hamzafarooq/) — newsletter for 15,000+ PMs and AI practitioners.

---

## What this is

Two scripts:

1. **`claude_battle.py`** — runs both models on identical PM prompts and saves raw outputs + timing
2. **`battle_eval.py`** — uses Claude Opus 4.7 as an independent judge to score both models on 5 PM-specific quality dimensions

The `results/` folder contains the actual outputs and scores from the April 17, 2026 run (the day Opus 4.7 launched).

---

## The 5 PM tasks tested

| Task | PM Skill |
|---|---|
| PRD from a 1-sentence brief | Requirements Writing |
| Backlog prioritization (RICE framework) | Prioritization & Strategy |
| Tech spec → exec summary rewrite | Stakeholder Communication |
| User research synthesis (5 quotes → insights) | Customer Insight |
| Go-to-market launch checklist | Launch & Execution |

---

## Quality scorecard (April 17, 2026)

Scored by Claude Opus 4.7 acting as independent judge. 1–10 per dimension.

| Task | Winner | Completeness | Actionability | PM Accuracy | Biz Reasoning | Clarity |
|---|---|---|---|---|---|---|
| PRD Writing | **Opus 4.6** | 4.6: 9 / 4.7: 6 | 4.6: 9 / 4.7: 7 | 4.6: 9 / 4.7: 8 | 4.6: 9 / 4.7: 8 | 4.6: 9 / 4.7: 6 |
| Backlog Prioritization | **Opus 4.7** | 4.6: 4 / 4.7: 8 | 4.6: 3 / 4.7: 8 | 4.6: 8 / 4.7: 6 | 4.6: 8 / 4.7: 7 | 4.6: 7 / 4.7: 8 |
| Exec Summary | **Opus 4.7** | tie 9/9 | 4.6: 8 / 4.7: 9 | 4.6: 8 / 4.7: 9 | 4.6: 8 / 4.7: 9 | tie 9/9 |
| User Research | **Opus 4.7** | tie 9/9 | 4.6: 8 / 4.7: 9 | 4.6: 9 / 4.7: 8 | 4.6: 8 / 4.7: 9 | tie 9/9 |
| GTM Checklist | **Opus 4.7** | 4.6: 7 / 4.7: 6 | 4.6: 8 / 4.7: 9 | tie 8/8 | 4.6: 8 / 4.7: 9 | 4.6: 7 / 4.7: 9 |
| **Avg** | **4.7 wins 4/5** | tie 7.6 | **4.7: 8.4** | **4.6: 8.4** | tie 8.3 | tie 8.2 |

**Key finding:** Opus 4.7 leads on Actionability (+1.2 avg). Opus 4.6 leads on PM Framework Accuracy (+0.6 avg). 4.6 won only the PRD task — because 4.7 hit its token limit and cut off mid-risk-section.

---

## Speed comparison

| Task | Opus 4.6 | Opus 4.7 | Speedup |
|---|---|---|---|
| PRD Writing | 22.2s | 16.3s | 27% |
| Backlog Prioritization | 21.1s | 14.4s | 32% |
| Exec Summary | 5.6s | 4.1s | 27% |
| User Research | 21.4s | 17.4s | 19% |
| GTM Checklist | 27.0s | 17.7s | 34% |

---

## Setup

```bash
git clone https://github.com/hamzafarooq/claude-battle-pm
cd claude-battle-pm
pip install -r requirements.txt
cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env
```

## Run the battle

```bash
# Run both models on all 5 tasks
python3 claude_battle.py

# Run quality evaluation (Claude-as-judge)
python3 battle_eval.py

# Just view the scorecard from existing results
python3 battle_eval.py --summary-only
```

---

## Routing guide for PMs

| Use case | Recommended model |
|---|---|
| PRD from scratch (full doc) | **Opus 4.6** (completeness edge) |
| Backlog prioritization | **Opus 4.7** (table + self-correction) |
| Exec / board summary | **Opus 4.7** (business framing) |
| User research synthesis | **Opus 4.7** (adds success metrics) |
| GTM planning (AI/regulated) | **Opus 4.7** (EU AI Act awareness) |
| Long narrative / persuasive writing | **Opus 4.6** |
| Agentic / multi-step workflows | **Opus 4.7** (reasoning visibility) |

---

## Extending this benchmark

To add new tasks, edit the `TASKS` list in `claude_battle.py`:

```python
{
    "id": "your_task_id",
    "name": "Human-readable name",
    "skill": "PM competency being tested",
    "prompt": "The exact prompt sent to both models",
    "eval_hint": "What a good answer looks like",
}
```

To compare different models, edit the `MODELS` dict:

```python
MODELS = {
    "Opus 4.6": "claude-opus-4-6",
    "Opus 4.7": "claude-opus-4-7",
    # "Sonnet 4.6": "claude-sonnet-4-6",
}
```

---

## Article

Full write-up with side-by-side output comparisons: *[Claude Opus 4.7 Review: Head-to-Head vs 4.6 on 5 Core PM Tasks](https://hamzafarooq.substack.com)*
