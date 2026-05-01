from pydantic import BaseModel, ConfigDict


class Requirement(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    code: str
    article_ref: str
    category: str
    title: str
    text: str
    applicability: str
    expected_evidence: str
    missing_info_hints: str
    source_basis: str


class RequirementListResponse(BaseModel):
    items: list[Requirement]
    count: int
