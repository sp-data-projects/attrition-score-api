from decimal import Decimal

import pytest
from starlette.testclient import TestClient

from api.auth import CurrentUser, Role, get_current_user, require_hr
from api.main import app


def _make_hr_user() -> CurrentUser:
    return CurrentUser(sub="hr-001", email="hr@example.com", role=Role.HR, employee_id="HR001")


def _make_manager_user(employee_id: str = "MGR001") -> CurrentUser:
    return CurrentUser(
        sub="mgr-001", email="mgr@example.com", role=Role.MANAGER, employee_id=employee_id
    )


def _seed_score(table, employee_id: str = "EMP001", manager_id: str = "MGR001") -> None:
    table.put_item(
        Item={
            "pk": f"EMP#{employee_id}",
            "sk": "SCORE#latest",
            "gsi1pk": f"MGR#{manager_id}",
            "gsi1sk": f"SCORE#{employee_id}",
            "gsi2pk": "SCORES",
            "gsi2sk": f"SCORE#2025-01-01T00:00:00#{employee_id}",
            "gsi3pk": "DEPT#Engineering",
            "gsi3sk": f"SCORE#{employee_id}",
            "employee_id": employee_id,
            "employee_name": "Test Employee",
            "department": "Engineering",
            "job_role": "Developer",
            "manager_id": manager_id,
            "score": Decimal("0.72"),
            "risk_level": "high",
            "top_factors": ["years_at_company", "monthly_income", "over_time"],
            "scored_at": "2025-01-01T00:00:00+00:00",
            "model_version": "0.1.0",
        }
    )


@pytest.fixture
def hr_client(dynamodb_table):
    from unittest.mock import patch

    import api.services.dynamo as dynamo_mod

    dynamo_mod._table = None

    app.dependency_overrides[get_current_user] = lambda: _make_hr_user()
    app.dependency_overrides[require_hr] = lambda: _make_hr_user()

    with patch("api.services.dynamo._get_table", return_value=dynamodb_table):
        yield TestClient(app), dynamodb_table

    app.dependency_overrides.clear()


@pytest.fixture
def mgr_client(dynamodb_table):
    from unittest.mock import patch

    import api.services.dynamo as dynamo_mod

    dynamo_mod._table = None

    def _override_mgr():
        return _make_manager_user("MGR001")

    app.dependency_overrides[get_current_user] = _override_mgr

    with patch("api.services.dynamo._get_table", return_value=dynamodb_table):
        yield TestClient(app), dynamodb_table

    app.dependency_overrides.clear()


def test_get_score_as_hr(hr_client):
    c, table = hr_client
    _seed_score(table)

    resp = c.get("/scores/EMP001")

    assert resp.status_code == 200
    data = resp.json()
    assert data["employee_id"] == "EMP001"
    assert data["score"] == 0.72
    assert data["risk_level"] == "high"


def test_get_score_as_own_manager(mgr_client):
    c, table = mgr_client
    _seed_score(table, manager_id="MGR001")

    resp = c.get("/scores/EMP001")

    assert resp.status_code == 200


def test_get_score_as_other_manager_forbidden(dynamodb_table):
    from unittest.mock import patch

    import api.services.dynamo as dynamo_mod

    dynamo_mod._table = None

    app.dependency_overrides[get_current_user] = lambda: _make_manager_user("MGR999")

    with patch("api.services.dynamo._get_table", return_value=dynamodb_table):
        c = TestClient(app)
        _seed_score(dynamodb_table, manager_id="MGR001")
        resp = c.get("/scores/EMP001")

    app.dependency_overrides.clear()
    assert resp.status_code == 403


def test_get_score_not_found(hr_client):
    c, _ = hr_client
    resp = c.get("/scores/NONEXISTENT")

    assert resp.status_code == 404


def test_get_team_scores(mgr_client):
    c, table = mgr_client
    _seed_score(table, employee_id="EMP001", manager_id="MGR001")
    _seed_score(table, employee_id="EMP002", manager_id="MGR001")

    resp = c.get("/scores/team/MGR001")

    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2


def test_get_team_scores_wrong_manager_forbidden(mgr_client):
    c, _ = mgr_client
    resp = c.get("/scores/team/MGR999")

    assert resp.status_code == 403


def test_list_scores_requires_hr(hr_client):
    c, _ = hr_client
    resp = c.get("/scores")

    assert resp.status_code == 200
