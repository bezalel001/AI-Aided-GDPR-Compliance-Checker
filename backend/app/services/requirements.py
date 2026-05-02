import csv
from functools import lru_cache
from pathlib import Path

from pydantic import ValidationError

from app.core.config import settings
from app.schemas.requirement import Requirement


REQUIRED_COLUMNS = {
    "code",
    "article_ref",
    "category",
    "title",
    "text",
    "applicability",
    "expected_evidence",
    "missing_info_hints",
    "source_basis",
}


class RequirementCatalogueError(ValueError):
    """Raised when the requirement catalogue cannot be loaded or validated."""


def load_requirements_from_csv(path: Path) -> list[Requirement]:
    if not path.exists():
        raise RequirementCatalogueError(f"Requirement catalogue not found: {path}")

    with path.open(newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        fieldnames = set(reader.fieldnames or [])
        missing_columns = sorted(REQUIRED_COLUMNS - fieldnames)
        if missing_columns:
            columns = ", ".join(missing_columns)
            raise RequirementCatalogueError(f"Missing required requirement columns: {columns}")

        requirements: list[Requirement] = []
        seen_codes: set[str] = set()
        for line_number, row in enumerate(reader, start=2):
            try:
                requirement = Requirement.model_validate(row)
            except ValidationError as exc:
                raise RequirementCatalogueError(
                    f"Invalid requirement row at line {line_number}: {exc}"
                ) from exc

            empty_fields = [
                column for column in REQUIRED_COLUMNS if not getattr(requirement, column)
            ]
            if empty_fields:
                fields = ", ".join(sorted(empty_fields))
                raise RequirementCatalogueError(
                    f"Requirement row at line {line_number} has empty fields: {fields}"
                )

            if requirement.code in seen_codes:
                raise RequirementCatalogueError(
                    f"Duplicate requirement code at line {line_number}: {requirement.code}"
                )

            seen_codes.add(requirement.code)
            requirements.append(requirement)

    return requirements


@lru_cache
def load_active_requirements() -> tuple[Requirement, ...]:
    path = Path(settings.requirements_csv_path)
    return tuple(load_requirements_from_csv(path))


def get_requirement_by_code(code: str) -> Requirement | None:
    normalized_code = code.strip().upper()
    return next(
        (requirement for requirement in load_active_requirements() if requirement.code == normalized_code),
        None,
    )
