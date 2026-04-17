#!/usr/bin/env python3
"""
Claude Battle — Quality Evaluator
===================================
Uses Claude as a judge to score Opus 4.6 vs Opus 4.7 responses
on 5 PM-specific quality dimensions per task.

Usage:
    python3 battle_eval.py                        # evaluates battle_results.json
    python3 battle_eval.py --input battle_results.json --output battle_eval.json
"""

import anthropic
import json
import os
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
# Evaluation dimensions (PM-specific)
# ---------------------------------------------------------------------------

DIMENSIONS = [
    {
        "id": "completeness",
        "label": "Completeness",
        "description": "Did the response address all required elements of the task? Nothing important missing.",
    },
    {
        "id": "actionability",
        "label": "Actionability",
        "description": "Can a PM immediately use this output? Is it concrete, specific, and decision-ready?",
    },
    {
        "id": "pm_accuracy",
        "label": "PM Framework Accuracy",
        "description": "Did the model apply PM frameworks (RICE, JTBD, user stories, etc.) correctly and precisely?",
    },
    {
        "id": "business_reasoning",
        "label": "Business Reasoning",
        "description": "Does the output show real business context awareness — tradeoffs, stakeholder impact, commercial implications?",
    },
    {
        "id": "clarity",
        "label": "Clarity & Structure",
        "description": "Is the output easy to scan, understand, and present? Good headers, tables, or bullets where appropriate.",
    },
]

EVAL_SYSTEM = """\
You are an expert evaluator assessing AI model outputs for Product Manager use cases.
You evaluate responses on specific quality dimensions using a 1-10 scale.
Be precise, critical, and fair. Do not inflate scores. A 10 means genuinely exceptional — hard to improve.
Always return valid JSON exactly matching the requested schema.
"""

EVAL_PROMPT_TEMPLATE = """\
You are evaluating two AI model responses to a PM task.

## Task
{task_name}

## Prompt given to both models
{prompt}

## Response A (Opus 4.6)
{response_a}

## Response B (Opus 4.7)
{response_b}

## Your job
Score EACH response on these dimensions (1-10 each):
{dimensions}

For each dimension, provide:
- score_a: integer 1-10 for Opus 4.6
- score_b: integer 1-10 for Opus 4.7
- reasoning: 1-2 sentences explaining the difference (or lack of it)

Also provide:
- overall_winner: "Opus 4.6" | "Opus 4.7" | "tie"
- overall_reasoning: 2-3 sentences explaining why, with specific examples from the outputs
- standout_moment: The single most interesting quality difference between the two (1 sentence, suitable for a blog post)

Return ONLY valid JSON in this exact schema:
{{
  "dimensions": {{
    "<dimension_id>": {{
      "score_a": <int>,
      "score_b": <int>,
      "reasoning": "<string>"
    }},
    ...
  }},
  "overall_winner": "<string>",
  "overall_reasoning": "<string>",
  "standout_moment": "<string>"
}}
"""

# ---------------------------------------------------------------------------
# Evaluator
# ---------------------------------------------------------------------------

def evaluate_task(client: anthropic.Anthropic, task: dict) -> dict:
    """Run Claude-as-judge on one task's two responses."""
    dims_desc = "\n".join(
        f"- **{d['label']}** ({d['id']}): {d['description']}"
        for d in DIMENSIONS
    )

    r_a = task["responses"].get("Opus 4.6", {})
    r_b = task["responses"].get("Opus 4.7", {})

    if "error" in r_a or "error" in r_b:
        return {"error": "One or both responses had errors, skipping evaluation."}

    prompt = EVAL_PROMPT_TEMPLATE.format(
        task_name=task["name"],
        prompt=task["prompt"],
        response_a=r_a["text"],
        response_b=r_b["text"],
        dimensions=dims_desc,
    )

    response = client.messages.create(
        model="claude-opus-4-7",   # judge model
        max_tokens=1500,
        system=EVAL_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = response.content[0].text.strip()
    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    return json.loads(raw)


def run_eval(input_path: str = "battle_results.json", output_path: str = "battle_eval.json"):
    client = anthropic.Anthropic()
    data = json.loads(Path(input_path).read_text())

    eval_results = {
        "run_at": data["run_at"],
        "eval_model": "claude-opus-4-7",
        "dimensions": [d["id"] for d in DIMENSIONS],
        "tasks": [],
    }

    for task in data["tasks"]:
        print(f"\nEvaluating: {task['name']}...", end=" ", flush=True)
        try:
            verdict = evaluate_task(client, task)
            task_eval = {
                "id": task["id"],
                "name": task["name"],
                "skill": task["skill"],
                "eval": verdict,
            }
            eval_results["tasks"].append(task_eval)
            winner = verdict.get("overall_winner", "?")
            print(f"Winner: {winner}")
        except Exception as e:
            print(f"ERROR: {e}")
            eval_results["tasks"].append({
                "id": task["id"],
                "name": task["name"],
                "skill": task["skill"],
                "eval": {"error": str(e)},
            })

    Path(output_path).write_text(json.dumps(eval_results, indent=2))
    print(f"\n✓ Eval saved to {output_path}")
    return eval_results


# ---------------------------------------------------------------------------
# Pretty summary
# ---------------------------------------------------------------------------

def print_eval_summary(eval_results: dict):
    print("\n" + "="*65)
    print("QUALITY SCORECARD: Opus 4.6 vs Opus 4.7")
    print("="*65)

    dim_totals = {d["id"]: {"a": 0, "b": 0, "n": 0} for d in DIMENSIONS}
    wins = {"Opus 4.6": 0, "Opus 4.7": 0, "tie": 0}

    for task in eval_results["tasks"]:
        ev = task.get("eval", {})
        if "error" in ev:
            print(f"\n[ {task['name']} ] — EVAL ERROR")
            continue

        print(f"\n[ {task['name']} ]  Winner: {ev.get('overall_winner', '?')}")
        print(f"  {ev.get('standout_moment', '')}")

        for dim in DIMENSIONS:
            d = ev.get("dimensions", {}).get(dim["id"], {})
            sa = d.get("score_a", 0)
            sb = d.get("score_b", 0)
            bar_a = "█" * sa + "░" * (10 - sa)
            bar_b = "█" * sb + "░" * (10 - sb)
            delta = sb - sa
            arrow = f"↑{delta}" if delta > 0 else (f"↓{abs(delta)}" if delta < 0 else "=")
            print(f"  {dim['label']:<30} 4.6: {bar_a} {sa:2d}  4.7: {bar_b} {sb:2d}  [{arrow}]")
            dim_totals[dim["id"]]["a"] += sa
            dim_totals[dim["id"]]["b"] += sb
            dim_totals[dim["id"]]["n"] += 1

        w = ev.get("overall_winner", "tie")
        if w in wins:
            wins[w] += 1

    print("\n" + "-"*65)
    print("AGGREGATE SCORES (avg across all tasks)")
    print("-"*65)
    for dim in DIMENSIONS:
        t = dim_totals[dim["id"]]
        n = t["n"] or 1
        avg_a = round(t["a"] / n, 1)
        avg_b = round(t["b"] / n, 1)
        winner = "4.7 ▶" if avg_b > avg_a else ("4.6 ▶" if avg_a > avg_b else "tie")
        print(f"  {dim['label']:<30} 4.6: {avg_a:4.1f}  4.7: {avg_b:4.1f}  {winner}")

    print("\n" + "-"*65)
    print(f"TASK WINS  —  Opus 4.6: {wins['Opus 4.6']}  |  Opus 4.7: {wins['Opus 4.7']}  |  Ties: {wins['tie']}")
    print("="*65)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="battle_results.json")
    parser.add_argument("--output", default="battle_eval.json")
    parser.add_argument("--summary-only", action="store_true")
    args = parser.parse_args()

    if args.summary_only:
        data = json.loads(Path(args.output).read_text())
        print_eval_summary(data)
    else:
        results = run_eval(args.input, args.output)
        print_eval_summary(results)
