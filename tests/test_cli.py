"""Tests for CLI behavior."""

import json

import httpx
from typer.testing import CliRunner

from pipedrive_checker.cli import app
from pipedrive_checker.models import DealsCheckResult, FunnelLateStageStats, NonConformingDeal

runner = CliRunner()


def _make_result(
    open_deals_count: int = 10,
    late_stage_deals_count: int = 3,
    late_stage_deals_without_activities_count: int = 1,
    funnel_late_stage_stats: list | None = None,
    non_conforming_late_stage_deals: list | None = None,
) -> DealsCheckResult:
    return DealsCheckResult(
        open_deals_count=open_deals_count,
        late_stage_deals_count=late_stage_deals_count,
        late_stage_deals_without_activities_count=late_stage_deals_without_activities_count,
        funnel_late_stage_stats=funnel_late_stage_stats
        or [
            FunnelLateStageStats(
                funnel_name="Main Funnel",
                open_deals_in_late_stages_count=3,
                deals_without_probability_percentage=33.33,
                deals_without_expected_close_date_percentage=33.33,
                deals_with_past_expected_close_date_percentage=33.33,
                deals_without_activities_with_future_expected_close_date_percentage=33.33,
            )
        ],
        non_conforming_late_stage_deals=non_conforming_late_stage_deals
        or [
            NonConformingDeal(
                funnel_name="Main Funnel",
                stage_name="Stage B",
                deal_id=1,
                deal_title="Deal 1",
                deal_owner="Alice",
                organization_name="Acme Corp",
                probability=None,
                issues=["Missing probability"],
            )
        ],
    )


def test_version_flag_prints_version_and_exits() -> None:
    """--version should print the package version and exit cleanly."""
    from importlib.metadata import version as package_version

    result = runner.invoke(app, ["--version"])

    assert result.exit_code == 0
    assert package_version("pipedrive-checker") in result.stdout


def test_deals_check_exits_with_error_when_token_missing(tmp_path, monkeypatch) -> None:
    """CLI should fail gracefully when API token env var is missing."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("PIPEDRIVE_API_TOKEN", raising=False)
    monkeypatch.setattr(
        "pipedrive_checker.service.get_dotenv_candidates",
        lambda: [tmp_path / ".env"],
    )

    result = runner.invoke(app, ["deals-check"])

    assert result.exit_code == 1
    assert "Missing required environment variable" in result.output


def test_deals_check_outputs_table_on_success(monkeypatch) -> None:
    """CLI should print tables when the check succeeds."""
    monkeypatch.setenv("PIPEDRIVE_API_TOKEN", "token")

    def fake_compute(client: object, token: str, late_stages_count: int) -> DealsCheckResult:
        assert late_stages_count == 2
        return _make_result()

    monkeypatch.setattr("pipedrive_checker.cli.compute_deals_check_result", fake_compute)

    result = runner.invoke(app, ["deals-check"])

    assert result.exit_code == 0
    assert "Pipedrive Deals Check" in result.stdout
    assert "Late-stage Open Deals by Funnel" in result.stdout
    assert "Open deals in last 2 stages" in result.stdout
    assert "% without expected close date" in result.stdout
    assert "% with past expected close date" in result.stdout
    assert "% without activities with future expected close date" in result.stdout
    assert "33.33%" in result.stdout


def test_deals_check_outputs_extended_table(monkeypatch) -> None:
    """CLI should print the extended non-conforming deals table with --extended."""
    monkeypatch.setenv("PIPEDRIVE_API_TOKEN", "token")

    def fake_compute(client: object, token: str, late_stages_count: int) -> DealsCheckResult:
        return _make_result(
            open_deals_count=2,
            late_stage_deals_count=1,
            late_stage_deals_without_activities_count=1,
            funnel_late_stage_stats=[],
            non_conforming_late_stage_deals=[
                NonConformingDeal(
                    funnel_name="Main Funnel",
                    stage_name="Stage C",
                    deal_id=123,
                    deal_title="Deal X",
                    deal_owner="Bob",
                    organization_name="Globex",
                    probability=75,
                    issues=["Missing expected close date"],
                )
            ],
        )

    monkeypatch.setattr("pipedrive_checker.cli.compute_deals_check_result", fake_compute)

    result = runner.invoke(app, ["deals-check", "--extended"])

    assert result.exit_code == 0
    assert "Non-conforming Late-stage Deals (Extended)" in result.stdout
    assert "Organization" in result.stdout
    assert "Globex" in result.stdout
    assert "Deal X" in result.stdout
    assert "Bob" in result.stdout
    assert "Missing expected close date" in result.stdout


def test_deals_check_exits_with_error_on_http_failure(monkeypatch) -> None:
    """CLI should fail gracefully when upstream HTTP call fails."""
    monkeypatch.setenv("PIPEDRIVE_API_TOKEN", "token")

    request = httpx.Request("GET", "https://api.pipedrive.com/v1/deals")
    response = httpx.Response(status_code=500, request=request)

    def fake_compute(client: object, token: str, late_stages_count: int) -> DealsCheckResult:
        raise httpx.HTTPStatusError(
            "Server error from Pipedrive",
            request=request,
            response=response,
        )

    monkeypatch.setattr("pipedrive_checker.cli.compute_deals_check_result", fake_compute)

    result = runner.invoke(app, ["deals-check"])

    assert result.exit_code == 1
    assert "Server error from Pipedrive" in result.output


def test_deals_check_passes_custom_stages_and_updates_header(monkeypatch) -> None:
    """CLI should pass --stages to service and reflect it in table header."""
    monkeypatch.setenv("PIPEDRIVE_API_TOKEN", "token")

    def fake_compute(client: object, token: str, late_stages_count: int) -> DealsCheckResult:
        assert late_stages_count == 3
        return _make_result(
            open_deals_count=1,
            late_stage_deals_count=0,
            late_stage_deals_without_activities_count=0,
            funnel_late_stage_stats=[],
            non_conforming_late_stage_deals=[],
        )

    monkeypatch.setattr("pipedrive_checker.cli.compute_deals_check_result", fake_compute)

    result = runner.invoke(app, ["deals-check", "--stages", "3"])

    assert result.exit_code == 0
    assert "Late-stage Open Deals by Funnel" in result.stdout


def test_deals_check_exits_with_error_on_invalid_stages_request(monkeypatch) -> None:
    """CLI should fail gracefully when requested stages exceed available stages."""
    monkeypatch.setenv("PIPEDRIVE_API_TOKEN", "token")

    def fake_compute(client: object, token: str, late_stages_count: int) -> DealsCheckResult:
        raise ValueError("Requested late stages exceeds available stages")

    monkeypatch.setattr("pipedrive_checker.cli.compute_deals_check_result", fake_compute)

    result = runner.invoke(app, ["deals-check", "--stages", "5"])

    assert result.exit_code == 1
    assert "Requested late stages exceeds available stages" in result.output


def test_deals_check_json_outputs_valid_json(monkeypatch) -> None:
    """--json should output valid JSON with all result fields to stdout."""
    monkeypatch.setenv("PIPEDRIVE_API_TOKEN", "token")

    def fake_compute(client: object, token: str, late_stages_count: int) -> DealsCheckResult:
        return _make_result()

    monkeypatch.setattr("pipedrive_checker.cli.compute_deals_check_result", fake_compute)

    result = runner.invoke(app, ["deals-check", "--json"])

    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["open_deals_count"] == 10
    assert data["late_stage_deals_count"] == 3
    assert data["late_stage_deals_without_activities_count"] == 1
    assert isinstance(data["funnel_late_stage_stats"], list)
    assert isinstance(data["non_conforming_late_stage_deals"], list)


def test_deals_check_json_suppresses_rich_tables(monkeypatch) -> None:
    """--json should not include rich table markup in stdout."""
    monkeypatch.setenv("PIPEDRIVE_API_TOKEN", "token")

    def fake_compute(client: object, token: str, late_stages_count: int) -> DealsCheckResult:
        return _make_result()

    monkeypatch.setattr("pipedrive_checker.cli.compute_deals_check_result", fake_compute)

    result = runner.invoke(app, ["deals-check", "--json"])

    assert result.exit_code == 0
    assert "Pipedrive Deals Check" not in result.stdout
    assert "Late-stage Open Deals by Funnel" not in result.stdout


def test_deals_check_quiet_suppresses_tables(monkeypatch) -> None:
    """--quiet should produce no stdout on success."""
    monkeypatch.setenv("PIPEDRIVE_API_TOKEN", "token")

    def fake_compute(client: object, token: str, late_stages_count: int) -> DealsCheckResult:
        return _make_result()

    monkeypatch.setattr("pipedrive_checker.cli.compute_deals_check_result", fake_compute)

    result = runner.invoke(app, ["deals-check", "--quiet"])

    assert result.exit_code == 0
    assert "Pipedrive Deals Check" not in result.stdout
    assert "Late-stage Open Deals by Funnel" not in result.stdout


def test_deals_check_error_includes_hint(tmp_path, monkeypatch) -> None:
    """CLI errors should include a 'Try ... --help' hint."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("PIPEDRIVE_API_TOKEN", raising=False)
    monkeypatch.setattr(
        "pipedrive_checker.service.get_dotenv_candidates",
        lambda: [tmp_path / ".env"],
    )

    result = runner.invoke(app, ["deals-check"])

    assert result.exit_code == 1
    assert "--help" in result.output
