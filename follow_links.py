"""Offline smoke check for the CP3 follow_links branch. Run from the lab root."""

import json
import os
from unittest.mock import patch

from kb import agentic_rag, llm


def main():
    question = "Can I use the 3D view together with map mode?"
    slug = "graph-nexus-features-3d-view"
    verdicts = iter([
        {"sufficient": False, "action": "follow_links", "arg": slug,
         "missing": "Check the related documentation links."},
        {"sufficient": True, "action": "answer"},
    ])

    def stub(system, prompt):
        if system == agentic_rag.JUDGE_SYSTEM:
            return json.dumps(next(verdicts))
        return "Offline test answer"

    with patch.dict(os.environ, {"LLM_PROVIDER": "stub"}), patch.object(llm, "STUB", stub):
        result = agentic_rag.answer(question)

    trace = result["trace"]
    print(json.dumps(trace, indent=2))
    assert [step["action"] for step in trace] == ["follow_links", "answer"], trace
    assert trace[0]["added"] == [f"{slug}#links"], trace
    assert result["steps"] == 2 and result["sufficient"], result
    print("PASS: follow_links added linked-page evidence.")


if __name__ == "__main__":
    main()
