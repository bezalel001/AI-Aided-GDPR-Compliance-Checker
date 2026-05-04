import json
import re


class HeuristicJudgeClient:
    """Fast local baseline judge for evaluation runs without Ollama."""

    model = "heuristic-keyword-judge"

    def generate_json(self, prompt: str) -> str:
        requirement_code = _extract_field(prompt, "code")
        chunks = _extract_chunks(prompt)
        evidence_text = " ".join(chunk["text"].lower() for chunk in chunks)
        cited_chunk_ids = _matching_chunk_ids(requirement_code, chunks)
        verdict = _classify(requirement_code, evidence_text, cited_chunk_ids)

        return json.dumps(
            {
                "verdict": verdict,
                "evidence_chunk_ids": cited_chunk_ids if verdict != "not_supported" else [],
                "explanation": "Heuristic baseline judgment based on keyword evidence.",
                "missing_info": [] if verdict == "supported" else ["Manual review required."],
                "confidence": 0.55 if verdict == "partially_supported" else 0.7,
            }
        )


def _extract_field(prompt: str, field_name: str) -> str:
    match = re.search(rf"^\s*{field_name}:\s*(.+)$", prompt, flags=re.MULTILINE)
    return match.group(1).strip() if match else ""


def _extract_chunks(prompt: str) -> list[dict[str, str]]:
    chunks: list[dict[str, str]] = []
    for block in prompt.split("chunk_id: ")[1:]:
        lines = block.splitlines()
        if not lines:
            continue
        chunk_id = lines[0].strip()
        text_marker = "text: "
        text_index = block.find(text_marker)
        text = block[text_index + len(text_marker) :].strip() if text_index >= 0 else ""
        chunks.append({"chunk_id": chunk_id, "text": text})
    return chunks


def _matching_chunk_ids(requirement_code: str, chunks: list[dict[str, str]]) -> list[str]:
    return [
        chunk["chunk_id"]
        for chunk in chunks
        if _chunk_matches(requirement_code, chunk["text"].lower())
    ][:2]


def _chunk_matches(requirement_code: str, text: str) -> bool:
    if requirement_code == "A13-01":
        return "controller" in text or "contact" in text or "@" in text
    if requirement_code == "A13-02":
        return "process" in text or "use your" in text or "provide the service" in text
    if requirement_code == "A13-05":
        return "share" in text or "provider" in text or "partner" in text or "processor" in text
    if requirement_code == "A13-06":
        return "outside" in text or "eea" in text or "international" in text or "transfer" in text
    if requirement_code == "A13-09":
        return "complaint" in text or "supervisory authority" in text
    if requirement_code == "A13-11":
        return "retain" in text or "retention" in text or "months" in text or "years" in text
    if requirement_code == "A13-12":
        return "access" in text or "deletion" in text or "portability" in text or "object" in text
    return False


def _classify(requirement_code: str, evidence_text: str, cited_chunk_ids: list[str]) -> str:
    if not cited_chunk_ids:
        return "not_supported"

    if requirement_code == "A13-01":
        has_identity = "controller" in evidence_text or "ltd" in evidence_text or "gmbh" in evidence_text
        has_contact = "@" in evidence_text or "contact" in evidence_text
        return "supported" if has_identity and has_contact else "partially_supported"

    if requirement_code == "A13-05":
        return "supported" if "payment" in evidence_text or "hosting" in evidence_text else "partially_supported"

    if requirement_code == "A13-06":
        has_safeguard = "safeguard" in evidence_text or "standard contractual" in evidence_text
        return "supported" if has_safeguard else "partially_supported"

    return "supported"
