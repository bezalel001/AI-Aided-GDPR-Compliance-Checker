from fastapi import APIRouter, HTTPException

from app.schemas.requirement import Requirement, RequirementListResponse
from app.services.requirements import get_requirement_by_code, load_active_requirements

router = APIRouter(prefix="/requirements", tags=["requirements"])


@router.get("", response_model=RequirementListResponse)
def list_requirements() -> RequirementListResponse:
    requirements = list(load_active_requirements())
    return RequirementListResponse(items=requirements, count=len(requirements))


@router.get("/{code}", response_model=Requirement)
def retrieve_requirement(code: str) -> Requirement:
    requirement = get_requirement_by_code(code)
    if requirement is None:
        raise HTTPException(status_code=404, detail="Requirement not found")
    return requirement
