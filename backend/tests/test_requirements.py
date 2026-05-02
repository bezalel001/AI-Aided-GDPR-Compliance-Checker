from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.requirements import RequirementCatalogueError, load_requirements_from_csv


HEADER = (
    "code,article_ref,category,title,text,applicability,"
    "expected_evidence,missing_info_hints,source_basis\n"
)


def test_load_requirements_from_csv_returns_valid_catalogue() -> None:
    requirements = load_requirements_from_csv(Path("data/gdpr_requirements.csv"))

    assert len(requirements) == 50
    assert requirements[0].code == "A12-01"
    assert requirements[-1].code == "A14-21"


def test_load_requirements_from_csv_rejects_missing_columns(tmp_path: Path) -> None:
    csv_path = tmp_path / "requirements.csv"
    csv_path.write_text("code,title\nA12-01,Clarity\n", encoding="utf-8")

    with pytest.raises(RequirementCatalogueError, match="Missing required requirement columns"):
        load_requirements_from_csv(csv_path)


def test_load_requirements_from_csv_rejects_duplicate_codes(tmp_path: Path) -> None:
    csv_path = tmp_path / "requirements.csv"
    row = (
        "A12-01,Art12(1),Presentation,Clarity,Requirement text,always,"
        "Expected evidence,Missing info,GDPR Article 12(1)\n"
    )
    csv_path.write_text(HEADER + row + row, encoding="utf-8")

    with pytest.raises(RequirementCatalogueError, match="Duplicate requirement code"):
        load_requirements_from_csv(csv_path)


def test_list_requirements_endpoint_returns_catalogue() -> None:
    client = TestClient(create_app())

    response = client.get("/api/v1/requirements")

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 50
    assert body["items"][0]["code"] == "A12-01"


def test_retrieve_requirement_endpoint_returns_single_requirement() -> None:
    client = TestClient(create_app())

    response = client.get("/api/v1/requirements/a13-06")

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == "A13-06"
    assert body["title"] == "Legal basis per purpose"


def test_retrieve_requirement_endpoint_returns_404_for_unknown_code() -> None:
    client = TestClient(create_app())

    response = client.get("/api/v1/requirements/unknown")

    assert response.status_code == 404
