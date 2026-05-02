import json
from dataclasses import dataclass
from typing import Protocol

from pydantic import ValidationError

from app.core.config import settings
from app.schemas.judgment import JudgeModelOutput, RequirementJudgmentResponse
from app.schemas.requirement import Requirement
from app.schemas.retrieval import RequirementRetrievalResult, RetrievedEvidenceChunk
from app.services.ollama import OllamaClient


class JudgeError(ValueError):
    """Raised when the judge cannot produce a valid grounded judgment."""


class JudgeClient(Protocol):
    model: str

    def generate_json(self, prompt: str) -> str:
        pass


_judge_client_override: JudgeClient | None = None


def set_judge_client_override(client: JudgeClient | None) -> None:
    global _judge_client_override
    _judge_client_override = client


@dataclass(frozen=True)
class JudgeExecution:
    output: JudgeModelOutput
    raw_output: str
    model_name: str
    prompt_version: str


def build_judge_prompt(
    *,
    requirement: Requirement,
    retrieval_result: RequirementRetrievalResult,
) -> str:
    evidence_lines = []
    for chunk in retrieval_result.chunks:
        evidence_lines.append(
            "\n".join(
                [
                    f"chunk_id: {chunk.chunk_id}",
                    f"paragraph_ids: {', '.join(chunk.paragraph_ids)}",
                    f"text: {chunk.text}",
                ]
            )
        )

    return f"""You are a GDPR transparency evidence judge.

Task:
Decide whether the retrieved evidence supports the requirement.

Rules:
- Use only the evidence chunks provided.
- Do not use outside knowledge.
- Prefer "unclear" if the evidence is ambiguous.
- A supported or partially_supported verdict must cite at least one evidence_chunk_id.
- evidence_chunk_ids must come only from the provided chunk_id values.
- Return strict JSON only.

Allowed verdict values:
- supported
- partially_supported
- not_supported
- unclear

Required JSON shape:
{{
  "verdict": "supported | partially_supported | not_supported | unclear",
  "evidence_chunk_ids": ["c0001"],
  "explanation": "Short explanation grounded in cited evidence.",
  "missing_info": ["Concrete missing item if any."],
  "confidence": 0.0
}}

Requirement:
code: {requirement.code}
article_ref: {requirement.article_ref}
title: {requirement.title}
text: {requirement.text}
expected_evidence: {requirement.expected_evidence}
missing_info_hints: {requirement.missing_info_hints}

Evidence chunks:
{chr(10).join(evidence_lines)}
"""


def parse_judge_output(raw_output: str) -> JudgeModelOutput:
    try:
        payload = json.loads(raw_output)
        payload = normalize_judge_payload(payload)
        return JudgeModelOutput.model_validate(payload)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise JudgeError(f"Judge returned invalid JSON: {exc}") from exc


def normalize_judge_payload(payload):
    if not isinstance(payload, dict):
        return payload

    normalized = dict(payload)
    normalized["missing_info"] = _normalize_string_list(normalized.get("missing_info"))
    normalized["evidence_chunk_ids"] = _normalize_string_list(
        normalized.get("evidence_chunk_ids")
    )
    return normalized


def _normalize_string_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        stripped = value.strip()
        return [stripped] if stripped else []
    if isinstance(value, list):
        return value
    return value


def validate_citations(
    *,
    output: JudgeModelOutput,
    retrieved_chunks: list[RetrievedEvidenceChunk],
) -> None:
    allowed_chunk_ids = {chunk.chunk_id for chunk in retrieved_chunks}
    invalid_ids = [
        chunk_id for chunk_id in output.evidence_chunk_ids if chunk_id not in allowed_chunk_ids
    ]
    if invalid_ids:
        raise JudgeError(f"Judge cited unknown evidence chunks: {', '.join(invalid_ids)}")

    if output.verdict in {"supported", "partially_supported"} and not output.evidence_chunk_ids:
        raise JudgeError(f"{output.verdict} verdict must cite evidence chunks")


def execute_judge(
    *,
    requirement: Requirement,
    retrieval_result: RequirementRetrievalResult,
    client: JudgeClient | None = None,
) -> JudgeExecution:
    judge_client = client or _judge_client_override or OllamaClient()
    prompt = build_judge_prompt(requirement=requirement, retrieval_result=retrieval_result)
    raw_output = judge_client.generate_json(prompt)
    output = parse_judge_output(raw_output)
    validate_citations(output=output, retrieved_chunks=retrieval_result.chunks)

    return JudgeExecution(
        output=output,
        raw_output=raw_output,
        model_name=judge_client.model,
        prompt_version=settings.judge_prompt_version,
    )


def judge_requirement(
    *,
    evidence_document_id,
    requirement: Requirement,
    retrieval_result: RequirementRetrievalResult,
    client: JudgeClient | None = None,
) -> RequirementJudgmentResponse:
    execution = execute_judge(
        requirement=requirement,
        retrieval_result=retrieval_result,
        client=client,
    )
    output = execution.output

    cited_chunks = [
        chunk for chunk in retrieval_result.chunks if chunk.chunk_id in output.evidence_chunk_ids
    ]

    return RequirementJudgmentResponse(
        evidence_document_id=evidence_document_id,
        requirement_code=requirement.code,
        requirement_title=requirement.title,
        article_ref=requirement.article_ref,
        verdict=output.verdict,
        evidence=cited_chunks,
        explanation=output.explanation,
        missing_info=output.missing_info,
        confidence=output.confidence,
        model_name=execution.model_name,
        prompt_version=execution.prompt_version,
    )
