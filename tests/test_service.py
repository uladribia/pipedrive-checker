"""Tests for service logic."""

from datetime import date
from pathlib import Path

import pytest

from pipedrive_checker.models import Deal, DealsCheckResult, Pipeline, Stage
from pipedrive_checker.service import (
    compute_deals_check_result,
    compute_funnel_late_stage_stats,
    get_api_token,
)


class FakeResponse:
    """Small fake response object for testing."""

    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        """Mimic successful status handling."""

    def json(self) -> dict:
        """Return configured payload."""
        return self._payload


class FakeClient:
    """A fake http client returning predefined payloads by URL."""

    def get(self, url: str, params: dict, timeout: float) -> FakeResponse:  # noqa: ARG002
        """Return fake data for service endpoints."""
        if url.endswith("/deals"):
            return FakeResponse(
                {
                    "success": True,
                    "data": [
                        {
                            "id": 1,
                            "title": "Deal 1",
                            "pipeline_id": 10,
                            "stage_id": 101,
                            "probability": None,
                            "expected_close_date": None,
                            "owner_name": "Alice",
                            "activities_count": 0,
                            "last_activity_date": None,
                            "next_activity_date": None,
                            "org_name": "Acme Corp",
                        },
                        {
                            "id": 2,
                            "title": "Deal 2",
                            "pipeline_id": 10,
                            "stage_id": 102,
                            "probability": 80,
                            "expected_close_date": "2020-03-01",
                            "owner_name": "Bob",
                            "activities_count": 1,
                            "last_activity_date": "2020-01-01",
                            "next_activity_date": None,
                            "org_name": None,
                        },
                    ],
                }
            )
        if url.endswith("/stages"):
            return FakeResponse(
                {
                    "success": True,
                    "data": [
                        {"id": 100, "pipeline_id": 10, "name": "Stage A", "order_nr": 1},
                        {"id": 101, "pipeline_id": 10, "name": "Stage B", "order_nr": 2},
                        {"id": 102, "pipeline_id": 10, "name": "Stage C", "order_nr": 3},
                    ],
                }
            )
        if url.endswith("/pipelines"):
            return FakeResponse(
                {
                    "success": True,
                    "data": [
                        {"id": 10, "name": "Main Funnel"},
                    ],
                }
            )
        raise AssertionError(f"Unexpected URL: {url}")


def test_compute_deals_check_result_counts_deals_without_activities() -> None:
    """It should compute activity and funnel late-stage metrics correctly."""
    result = compute_deals_check_result(client=FakeClient(), token="token")

    assert isinstance(result, DealsCheckResult)
    assert result.open_deals_count == 2
    # both deals are in the last 2 stages (stages B and C), deal 1 has no activities
    assert result.late_stage_deals_count == 2
    assert result.late_stage_deals_without_activities_count == 1
    assert result.late_stage_deals_without_activities_percentage == 50.0

    assert len(result.funnel_late_stage_stats) == 1
    funnel_stats = result.funnel_late_stage_stats[0]
    assert funnel_stats.funnel_name == "Main Funnel"
    assert funnel_stats.open_deals_in_late_stages_count == 2
    assert funnel_stats.deals_without_probability_percentage == 50.0
    assert funnel_stats.deals_without_expected_close_date_percentage == 50.0
    assert funnel_stats.deals_with_past_expected_close_date_percentage == 50.0
    assert funnel_stats.deals_without_activities_with_future_expected_close_date_percentage == 0.0

    assert len(result.non_conforming_late_stage_deals) == 2
    # sorted by funnel, then stage order (B before C), then owner
    alice = result.non_conforming_late_stage_deals[0]
    assert alice.deal_owner == "Alice"
    assert alice.stage_name == "Stage B"
    assert alice.probability is None
    assert alice.organization_name == "Acme Corp"
    assert alice.issues == ["Missing probability", "Missing expected close date"]
    bob = result.non_conforming_late_stage_deals[1]
    assert bob.deal_owner == "Bob"
    assert bob.stage_name == "Stage C"
    assert bob.probability == 80
    assert bob.organization_name is None
    assert bob.issues == ["Expected close date is in the past"]


def test_compute_non_conforming_late_stage_deals_sorted_by_funnel_stage_owner() -> None:
    """Non-conforming deals should be sorted by funnel name, stage order, then owner."""
    from pipedrive_checker.service import compute_non_conforming_late_stage_deals

    result = compute_non_conforming_late_stage_deals(
        open_deals=[
            Deal(
                id=1, title="D1", pipeline_id=10, stage_id=102, probability=None, owner_name="Zara"
            ),
            Deal(
                id=2, title="D2", pipeline_id=10, stage_id=101, probability=None, owner_name="Bob"
            ),
            Deal(
                id=3, title="D3", pipeline_id=10, stage_id=101, probability=None, owner_name="Alice"
            ),
        ],
        stages=[
            Stage(id=100, pipeline_id=10, name="Stage A", order_nr=1),
            Stage(id=101, pipeline_id=10, name="Stage B", order_nr=2),
            Stage(id=102, pipeline_id=10, name="Stage C", order_nr=3),
        ],
        pipelines=[Pipeline(id=10, name="Main Funnel")],
        late_stages_count=2,
    )

    assert len(result) == 3
    # Stage B (order 2) comes before Stage C (order 3), then by owner within stage
    assert result[0].stage_name == "Stage B"
    assert result[0].deal_owner == "Alice"
    assert result[1].stage_name == "Stage B"
    assert result[1].deal_owner == "Bob"
    assert result[2].stage_name == "Stage C"
    assert result[2].deal_owner == "Zara"


def test_compute_non_conforming_late_stage_deals_sorted_by_probability_desc() -> None:
    """Deals with same funnel/stage/owner are sorted by probability descending, None last."""
    from pipedrive_checker.service import compute_non_conforming_late_stage_deals

    result = compute_non_conforming_late_stage_deals(
        open_deals=[
            Deal(
                id=1,
                title="D1",
                pipeline_id=10,
                stage_id=101,
                probability=20,
                owner_name="Alice",
                expected_close_date="2020-01-01",
            ),
            Deal(
                id=2,
                title="D2",
                pipeline_id=10,
                stage_id=101,
                probability=80,
                owner_name="Alice",
                expected_close_date="2020-01-01",
            ),
            Deal(
                id=3,
                title="D3",
                pipeline_id=10,
                stage_id=101,
                probability=None,
                owner_name="Alice",
                expected_close_date="2020-01-01",
            ),
        ],
        stages=[
            Stage(id=100, pipeline_id=10, name="Stage A", order_nr=1),
            Stage(id=101, pipeline_id=10, name="Stage B", order_nr=2),
        ],
        pipelines=[Pipeline(id=10, name="Main Funnel")],
        late_stages_count=1,
    )

    assert len(result) == 3
    assert result[0].probability == 80
    assert result[1].probability == 20
    assert result[2].probability is None


def test_compute_funnel_late_stage_stats_tracks_no_activity_with_future_date() -> None:
    """It should compute no-activity late-stage deals with future close date percentage."""
    stats = compute_funnel_late_stage_stats(
        open_deals=[
            Deal(
                id=10,
                title="Future + no activities",
                pipeline_id=7,
                stage_id=72,
                expected_close_date="2030-01-02",
            ),
            Deal(
                id=11,
                title="Future + has activities",
                pipeline_id=7,
                stage_id=73,
                expected_close_date="2030-01-03",
            ),
        ],
        stages=[
            Stage(id=71, pipeline_id=7, name="A", order_nr=1),
            Stage(id=72, pipeline_id=7, name="B", order_nr=2),
            Stage(id=73, pipeline_id=7, name="C", order_nr=3),
        ],
        pipelines=[Pipeline(id=7, name="Pipeline 7")],
        activities_count_by_deal={10: 0, 11: 2},
        today=date(2030, 1, 1),
    )

    assert len(stats) == 1
    assert stats[0].deals_without_activities_with_future_expected_close_date_percentage == 50.0


def test_compute_funnel_late_stage_stats_supports_custom_stages_count() -> None:
    """It should include the requested number of latest stages in funnel metrics."""
    stats = compute_funnel_late_stage_stats(
        open_deals=[
            Deal(id=20, title="S1", pipeline_id=8, stage_id=81),
            Deal(id=21, title="S2", pipeline_id=8, stage_id=82),
            Deal(id=22, title="S3", pipeline_id=8, stage_id=83),
        ],
        stages=[
            Stage(id=81, pipeline_id=8, name="A", order_nr=1),
            Stage(id=82, pipeline_id=8, name="B", order_nr=2),
            Stage(id=83, pipeline_id=8, name="C", order_nr=3),
        ],
        pipelines=[Pipeline(id=8, name="Pipeline 8")],
        late_stages_count=3,
    )

    assert len(stats) == 1
    assert stats[0].open_deals_in_late_stages_count == 3


def test_compute_funnel_late_stage_stats_raises_when_requested_stages_too_many() -> None:
    """It should raise when requested late stages exceed available stages."""
    with pytest.raises(ValueError, match="Requested late stages exceeds available stages"):
        compute_funnel_late_stage_stats(
            open_deals=[Deal(id=30, title="Only stage", pipeline_id=9, stage_id=91)],
            stages=[Stage(id=91, pipeline_id=9, name="A", order_nr=1)],
            pipelines=[Pipeline(id=9, name="Pipeline 9")],
            late_stages_count=2,
        )


def test_get_api_token_loads_from_dotenv(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """It should load token from .env when environment variable is not exported."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("PIPEDRIVE_API_TOKEN", raising=False)
    (tmp_path / ".env").write_text("PIPEDRIVE_API_TOKEN=dotenv-token\n", encoding="utf-8")
    monkeypatch.setattr(
        "pipedrive_checker.service.get_dotenv_candidates",
        lambda: [tmp_path / ".env"],
    )

    token = get_api_token()

    assert token == "dotenv-token"


def test_get_api_token_loads_from_parent_dotenv(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """It should load token from parent directories when run outside project root."""
    nested_path = tmp_path / "nested" / "folder"
    nested_path.mkdir(parents=True)
    (tmp_path / ".env").write_text("PIPEDRIVE_API_TOKEN=parent-token\n", encoding="utf-8")

    monkeypatch.chdir(nested_path)
    monkeypatch.delenv("PIPEDRIVE_API_TOKEN", raising=False)
    monkeypatch.setattr(
        "pipedrive_checker.service.get_dotenv_candidates",
        lambda: [nested_path / ".env", tmp_path / ".env"],
    )

    token = get_api_token()

    assert token == "parent-token"


def test_get_api_token_raises_when_missing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """It should raise when env token and dotenv token are missing."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("PIPEDRIVE_API_TOKEN", raising=False)
    monkeypatch.setattr(
        "pipedrive_checker.service.get_dotenv_candidates",
        lambda: [tmp_path / ".env"],
    )

    with pytest.raises(ValueError, match="PIPEDRIVE_API_TOKEN"):
        get_api_token()
