"""
ECHO Explainer Fine-Tuning & Few-Shot Preparation Module (Phase 5).
Converts massive_real_world.json and benchmark suites into structured JSONL training data
and Ollama Modelfile datasets for expert SQL error explanation.
"""

import json
from pathlib import Path
from typing import List, Dict, Any

class ExplainerFineTunePrep:
    def __init__(self, cases_dir: str = "benchmark/cases"):
        self.cases_dir = Path(cases_dir)

    def load_massive_cases(self) -> List[Dict[str, Any]]:
        path = self.cases_dir / "massive_real_world.json"
        if not path.exists():
            return []
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except Exception:
            return []

    def generate_few_shot_exemplars(self, limit: int = 50) -> List[Dict[str, str]]:
        cases = self.load_massive_cases()
        exemplars = []

        for case in cases[:limit]:
            sql = case.get("sql", "")
            desc = case.get("description", "")
            if not sql or not desc:
                continue

            user_prompt = f"SQL Query:\n{sql}\n\nTask: Explain what this query does in plain enterprise language."
            assistant_response = json.dumps({
                "summary": f"This query retrieves data based on the requirement: {desc}",
                "why_it_happened": f"The query executes against the table structure: {case.get('context', 'standard schema')}.",
                "fix_and_proof": "The query is syntactically valid and represents a standard retrieval pattern."
            })

            exemplars.append({
                "user": user_prompt,
                "assistant": assistant_response
            })

        return exemplars

    def export_jsonl(self, output_path: str = "Engine/explainer/finetune_dataset.jsonl") -> int:
        exemplars = self.generate_few_shot_exemplars(limit=500)
        out_p = Path(output_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)

        count = 0
        with open(out_p, "w", encoding="utf-8") as f:
            for ex in exemplars:
                record = {
                    "messages": [
                        {"role": "system", "content": "You are ECHO, an expert SQL explanation assistant."},
                        {"role": "user", "content": ex["user"]},
                        {"role": "assistant", "content": ex["assistant"]}
                    ]
                }
                f.write(json.dumps(record) + "\n")
                count += 1

        return count

if __name__ == "__main__":
    prep = ExplainerFineTunePrep()
    n = prep.export_jsonl()
    print(f"Exported {n} training records for Explainer fine-tuning.")
