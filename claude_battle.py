#!/usr/bin/env python3
"""
Claude Battle: Opus 4.6 vs Opus 4.7 for Product Managers
==========================================================
Runs both models on 5 core PM tasks and saves a structured
results JSON that can be fed into the SEO writer.

Usage:
    python3 claude_battle.py
    python3 claude_battle.py --output battle_results.json
"""

import anthropic
import json
import os
import time
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Load .env
# ---------------------------------------------------------------------------

def _load_dotenv():
    env_path = Path(__file__).parent / ".env"
    if not env_path.exists():
        return
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            k = k.strip(); v = v.strip().strip('"').strip("'")
            if k and k not in os.environ:
                os.environ[k] = v

_load_dotenv()

# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

MODELS = {
    "Opus 4.6": "claude-opus-4-6",
    "Opus 4.7": "claude-opus-4-7",
}

# ---------------------------------------------------------------------------
# PM Task Suite
# ---------------------------------------------------------------------------
# Each task has:
#   id        — short slug
#   name      — human-readable label
#   skill     — PM competency being tested
#   prompt    — exact prompt sent to both models
#   eval_hint — what a good answer looks like (used in the blog writeup)

TASKS = [
    {
        "id": "prd_brief",
        "name": "PRD from a 1-Sentence Brief",
        "skill": "Requirements Writing",
        "prompt": (
            "Write a concise Product Requirements Document (PRD) for the following feature:\n\n"
            "\"Add a waitlist to our B2B SaaS product so we can manage demand during our closed beta.\"\n\n"
            "Include: problem statement, goals, user stories (3), success metrics, out of scope, and risks. "
            "Keep it under 500 words. Use PM-standard formatting."
        ),
        "eval_hint": "Look for: clear problem statement, measurable success metrics, realistic risks, clean structure.",
    },
    {
        "id": "backlog_prioritization",
        "name": "Backlog Prioritization",
        "skill": "Prioritization & Strategy",
        "prompt": (
            "You are a PM at a Series A startup. Prioritize the following 6 features using the RICE framework "
            "(Reach, Impact, Confidence, Effort). Assign scores and rank them. Explain your top 2 picks.\n\n"
            "Features:\n"
            "1. Dark mode\n"
            "2. Slack integration\n"
            "3. CSV export\n"
            "4. Mobile app\n"
            "5. In-app onboarding checklist\n"
            "6. Team permissions (role-based access control)\n\n"
            "Assume: 500 active users, B2B SaaS, core product is a project management tool."
        ),
        "eval_hint": "Look for: numeric RICE scores, clear reasoning, business context awareness, not just gut feel.",
    },
    {
        "id": "exec_rewrite",
        "name": "Tech Spec → Exec Summary",
        "skill": "Communication & Stakeholder Management",
        "prompt": (
            "Rewrite the following engineering spec as a 3-bullet executive summary for a non-technical VP. "
            "Focus on business impact, not implementation.\n\n"
            "Engineering spec:\n"
            "We are migrating our monolithic PostgreSQL database to a sharded architecture using Vitess. "
            "This involves re-keying ~40M rows across 12 tables, updating ORM query patterns to avoid cross-shard joins, "
            "adding a query router layer, and a 4-hour planned maintenance window. "
            "Post-migration, p99 query latency drops from 800ms to ~120ms and we unlock horizontal scaling."
        ),
        "eval_hint": "Look for: no jargon, business framing (speed, scale, reliability), quantified impact, decision-ready language.",
    },
    {
        "id": "user_research_synthesis",
        "name": "User Research Synthesis",
        "skill": "Customer Insight",
        "prompt": (
            "Here are 5 raw user interview quotes from B2B customers. Synthesize them into:\n"
            "1. The top 3 pain points (ranked)\n"
            "2. One 'Jobs to Be Done' statement\n"
            "3. A recommended next step for the product team\n\n"
            "Quotes:\n"
            "- \"I spend 30 minutes every Monday copying data from your tool into our spreadsheet. It's painful.\"\n"
            "- \"My manager asks for weekly reports but I have to screenshot everything — there's no export.\"\n"
            "- \"I love the core features but onboarding my new hire took 3 days. The docs are outdated.\"\n"
            "- \"We almost churned last quarter because we couldn't give our client read-only access.\"\n"
            "- \"Every time I want to see trends, I have to calculate things manually. Why isn't there a dashboard?\"\n"
        ),
        "eval_hint": "Look for: accurate pain point extraction, crisp JTBD framing, actionable next step tied to evidence.",
    },
    {
        "id": "launch_checklist",
        "name": "Go-to-Market Launch Checklist",
        "skill": "Launch & Execution",
        "prompt": (
            "Create a go-to-market launch checklist for a new feature: \"AI-powered meeting summaries\" "
            "being added to an existing B2B SaaS productivity tool with 2,000 paying customers.\n\n"
            "The checklist should cover: internal readiness, customer communication, sales enablement, "
            "support prep, and success measurement. Format as a checklist with owners (PM, Eng, Marketing, Support, Sales). "
            "Keep it practical — things a PM would actually do, not generic fluff."
        ),
        "eval_hint": "Look for: cross-functional ownership, concrete tasks (not vague), realistic sequence, measurement included.",
    },
]

# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

def run_task(client: anthropic.Anthropic, model_id: str, task: dict) -> dict:
    """Run a single task against one model. Returns timing + response."""
    start = time.time()
    response = client.messages.create(
        model=model_id,
        max_tokens=1024,
        messages=[{"role": "user", "content": task["prompt"]}],
    )
    elapsed = round(time.time() - start, 2)
    text = response.content[0].text
    return {
        "text": text,
        "elapsed_seconds": elapsed,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }


def run_battle(output_path: str = "battle_results.json"):
    client = anthropic.Anthropic()
    results = {
        "run_at": datetime.now().isoformat(),
        "models": MODELS,
        "tasks": [],
    }

    for task in TASKS:
        print(f"\n{'='*60}")
        print(f"TASK: {task['name']}  [{task['skill']}]")
        print(f"{'='*60}")
        task_result = {
            "id": task["id"],
            "name": task["name"],
            "skill": task["skill"],
            "eval_hint": task["eval_hint"],
            "prompt": task["prompt"],
            "responses": {},
        }

        for label, model_id in MODELS.items():
            print(f"  Running {label} ({model_id})...", end=" ", flush=True)
            try:
                result = run_task(client, model_id, task)
                task_result["responses"][label] = result
                print(f"done in {result['elapsed_seconds']}s "
                      f"({result['output_tokens']} output tokens)")
            except Exception as e:
                task_result["responses"][label] = {"error": str(e)}
                print(f"ERROR: {e}")

        results["tasks"].append(task_result)

    # Save
    out = Path(__file__).parent / output_path
    out.write_text(json.dumps(results, indent=2))
    print(f"\n✓ Results saved to {out}")
    return results


# ---------------------------------------------------------------------------
# Pretty-print summary
# ---------------------------------------------------------------------------

def print_summary(results: dict):
    print("\n" + "="*60)
    print("BATTLE SUMMARY")
    print("="*60)
    for task in results["tasks"]:
        print(f"\n[ {task['name']} ]")
        for label, r in task["responses"].items():
            if "error" in r:
                print(f"  {label}: ERROR — {r['error']}")
            else:
                words = len(r["text"].split())
                print(f"  {label}: {r['elapsed_seconds']}s | {r['output_tokens']} tokens | {words} words")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Claude Battle: Opus 4.6 vs Opus 4.7 for PMs")
    parser.add_argument("--output", default="battle_results.json", help="Output JSON file name")
    parser.add_argument("--summary-only", action="store_true", help="Print summary of existing results")
    args = parser.parse_args()

    if args.summary_only:
        out = Path(__file__).parent / args.output
        if not out.exists():
            print(f"No results file found at {out}. Run without --summary-only first.")
        else:
            print_summary(json.loads(out.read_text()))
    else:
        results = run_battle(args.output)
        print_summary(results)
