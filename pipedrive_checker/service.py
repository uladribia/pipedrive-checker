"""Service layer for interacting with Pipedrive and computing deal activity metrics."""

from __future__ import annotations

import asyncio
import os
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any, Final

import httpx

from pipedrive_checker.models import (
    ActivitiesResponse,
    Deal,
    DealsCheckResult,
    DealsResponse,
    FunnelLateStageStats,
    NonConformingDeal,
    Pipeline,
    PipelinesResponse,
    Stage,
    StagesResponse,
)

PIPEDRIVE_BASE_URL: Final[str] = "https://api.pipedrive.com/v1"
PIPEDRIVE_TOKEN_ENV_VAR: Final[str] = "PIPEDRIVE_API_TOKEN"
ACTIVITIES_CONCURRENCY: Final[int] = 5
ACTIVITIES_MAX_RETRIES: Final[int] = 3


def load_token_from_dotenv(dotenv_path: Path) -> str | None:
    """Load API token value from a dotenv file if present."""
    if not dotenv_path.exists():
        return None

    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if not line.startswith(f"{PIPEDRIVE_TOKEN_ENV_VAR}="):
            continue

        value = line.split("=", maxsplit=1)[1].strip().strip('"').strip("'")
        if value:
            return value

    return None


def get_dotenv_candidates() -> list[Path]:
    """Return dotenv candidate paths to resolve token outside project root."""
    cwd = Path.cwd().resolve()
    repo_root = Path(__file__).resolve().parents[1]
    home = Path.home()

    candidates: list[Path] = [cwd / ".env"]
    candidates.extend(parent / ".env" for parent in cwd.parents)
    candidates.extend(
        [
            repo_root / ".env",
            home / ".config" / "pipedrive-checker" / ".env",
            home / ".pipedrive-checker.env",
        ]
    )

    unique_candidates: list[Path] = []
    seen: set[Path] = set()
    for candidate in candidates:
        if candidate in seen:
            continue
        seen.add(candidate)
        unique_candidates.append(candidate)

    return unique_candidates


def get_api_token() -> str:
    """Return the API token from environment or dotenv fallbacks."""
    token = os.getenv(PIPEDRIVE_TOKEN_ENV_VAR)
    if token:
        return token

    for dotenv_path in get_dotenv_candidates():
        dotenv_token = load_token_from_dotenv(dotenv_path)
        if not dotenv_token:
            continue
        return dotenv_token

    raise ValueError(f"Missing required environment variable: {PIPEDRIVE_TOKEN_ENV_VAR}")


def fetch_open_deals(client: Any, token: str) -> list[Deal]:
    """Fetch open deals from Pipedrive using GET /deals with status=open."""
    response = client.get(
        f"{PIPEDRIVE_BASE_URL}/deals",
        params={"api_token": token, "status": "open", "start": 0, "limit": 500},
        timeout=30.0,
    )
    response.raise_for_status()
    payload = DealsResponse.model_validate(response.json())
    return payload.data or []


def fetch_stages(client: Any, token: str) -> list[Stage]:
    """Fetch all stages from Pipedrive using GET /stages."""
    response = client.get(
        f"{PIPEDRIVE_BASE_URL}/stages",
        params={"api_token": token},
        timeout=30.0,
    )
    response.raise_for_status()
    payload = StagesResponse.model_validate(response.json())
    return payload.data or []


def fetch_pipelines(client: Any, token: str) -> list[Pipeline]:
    """Fetch all pipelines from Pipedrive using GET /pipelines."""
    response = client.get(
        f"{PIPEDRIVE_BASE_URL}/pipelines",
        params={"api_token": token},
        timeout=30.0,
    )
    response.raise_for_status()
    payload = PipelinesResponse.model_validate(response.json())
    return payload.data or []


def fetch_deal_activities_count(client: Any, token: str, deal_id: int) -> int:
    """Fetch activities for a single deal and return how many activities are linked."""
    response = client.get(
        f"{PIPEDRIVE_BASE_URL}/deals/{deal_id}/activities",
        params={"api_token": token, "start": 0, "limit": 500},
        timeout=30.0,
    )
    response.raise_for_status()
    payload = ActivitiesResponse.model_validate(response.json())
    return len(payload.data or [])


def get_deal_owner_name(deal: Deal) -> str:
    """Return deal owner name from owner_name or nested user object."""
    if deal.owner_name:
        return deal.owner_name

    if deal.user_id and isinstance(deal.user_id.get("name"), str):
        return str(deal.user_id["name"])

    return "Unknown"


def classify_expected_close_date(expected_close_date: str | None, today: date) -> str:
    """Classify expected close date as missing, past, or ok."""
    if expected_close_date is None:
        return "missing"

    try:
        parsed_expected_close_date = date.fromisoformat(expected_close_date)
    except ValueError:
        return "missing"

    if parsed_expected_close_date < today:
        return "past"

    return "ok"


def has_expected_close_date_in_future(expected_close_date: str | None, today: date) -> bool:
    """Return whether expected close date is set and strictly in the future."""
    if expected_close_date is None:
        return False

    try:
        parsed_expected_close_date = date.fromisoformat(expected_close_date)
    except ValueError:
        return False

    return parsed_expected_close_date > today


def get_last_stage_ids_by_pipeline(
    stages: list[Stage],
    late_stages_count: int,
) -> dict[int, set[int]]:
    """Return stage IDs for the requested number of last stages of each pipeline."""
    if late_stages_count < 1:
        raise ValueError("--stages must be at least 1")

    stages_by_pipeline: dict[int, list[Stage]] = defaultdict(list)
    for stage in stages:
        stages_by_pipeline[stage.pipeline_id].append(stage)

    last_stage_ids_by_pipeline: dict[int, set[int]] = {}
    for pipeline_id, pipeline_stages in stages_by_pipeline.items():
        if late_stages_count > len(pipeline_stages):
            raise ValueError(
                "Requested late stages exceeds available stages "
                f"for pipeline {pipeline_id}: requested {late_stages_count}, "
                f"available {len(pipeline_stages)}"
            )

        ordered_stages = sorted(pipeline_stages, key=lambda current_stage: current_stage.order_nr)
        last_stage_ids_by_pipeline[pipeline_id] = {
            stage.id for stage in ordered_stages[-late_stages_count:]
        }

    return last_stage_ids_by_pipeline


def compute_funnel_late_stage_stats(
    open_deals: list[Deal],
    stages: list[Stage],
    pipelines: list[Pipeline],
    late_stages_count: int = 2,
    activities_count_by_deal: dict[int, int] | None = None,
    today: date | None = None,
) -> list[FunnelLateStageStats]:
    """Compute funnel metrics for open deals in requested number of late stages by pipeline."""
    reference_date = today or date.today()
    activities_by_deal = activities_count_by_deal or {}
    last_stage_ids_by_pipeline = get_last_stage_ids_by_pipeline(
        stages=stages,
        late_stages_count=late_stages_count,
    )
    pipeline_names = {pipeline.id: pipeline.name for pipeline in pipelines}
    stats: list[FunnelLateStageStats] = []

    for pipeline_id, stage_ids in last_stage_ids_by_pipeline.items():
        deals_in_late_stages = [
            deal
            for deal in open_deals
            if deal.pipeline_id == pipeline_id and deal.stage_id in stage_ids
        ]
        total = len(deals_in_late_stages)

        if total == 0:
            without_probability_percentage = 0.0
            without_expected_close_date_percentage = 0.0
            with_past_expected_close_date_percentage = 0.0
            without_activities_with_future_expected_close_date_percentage = 0.0
        else:
            missing_probability_count = 0
            missing_expected_close_date_count = 0
            past_expected_close_date_count = 0
            without_activities_with_future_expected_close_date_count = 0

            for deal in deals_in_late_stages:
                if deal.probability is None:
                    missing_probability_count += 1

                close_date_status = classify_expected_close_date(
                    deal.expected_close_date,
                    reference_date,
                )
                if close_date_status == "missing":
                    missing_expected_close_date_count += 1
                elif close_date_status == "past":
                    past_expected_close_date_count += 1

                if activities_by_deal.get(deal.id, 0) == 0 and has_expected_close_date_in_future(
                    deal.expected_close_date,
                    reference_date,
                ):
                    without_activities_with_future_expected_close_date_count += 1

            without_probability_percentage = (missing_probability_count / total) * 100
            without_expected_close_date_percentage = (
                missing_expected_close_date_count / total
            ) * 100
            with_past_expected_close_date_percentage = (
                past_expected_close_date_count / total
            ) * 100
            without_activities_with_future_expected_close_date_percentage = (
                without_activities_with_future_expected_close_date_count / total
            ) * 100

        stats.append(
            FunnelLateStageStats(
                funnel_name=pipeline_names.get(pipeline_id, f"Pipeline {pipeline_id}"),
                open_deals_in_late_stages_count=total,
                deals_without_probability_percentage=without_probability_percentage,
                deals_without_expected_close_date_percentage=without_expected_close_date_percentage,
                deals_with_past_expected_close_date_percentage=with_past_expected_close_date_percentage,
                deals_without_activities_with_future_expected_close_date_percentage=(
                    without_activities_with_future_expected_close_date_percentage
                ),
            )
        )

    return sorted(stats, key=lambda current_stats: current_stats.funnel_name)


def compute_non_conforming_late_stage_deals(
    open_deals: list[Deal],
    stages: list[Stage],
    pipelines: list[Pipeline],
    late_stages_count: int = 2,
    today: date | None = None,
) -> list[NonConformingDeal]:
    """List late-stage open deals that fail probability/date checks, grouped by funnel."""
    reference_date = today or date.today()
    last_stage_ids_by_pipeline = get_last_stage_ids_by_pipeline(
        stages=stages,
        late_stages_count=late_stages_count,
    )
    pipeline_names = {pipeline.id: pipeline.name for pipeline in pipelines}
    stage_by_id = {stage.id: stage for stage in stages}

    non_conforming_with_sort_key: list[tuple[tuple[str, int, str], NonConformingDeal]] = []

    for deal in open_deals:
        if deal.pipeline_id is None or deal.stage_id is None:
            continue
        if deal.pipeline_id not in last_stage_ids_by_pipeline:
            continue
        if deal.stage_id not in last_stage_ids_by_pipeline[deal.pipeline_id]:
            continue

        issues: list[str] = []
        if deal.probability is None:
            issues.append("Missing probability")

        close_date_status = classify_expected_close_date(deal.expected_close_date, reference_date)
        if close_date_status == "missing":
            issues.append("Missing expected close date")
        elif close_date_status == "past":
            issues.append("Expected close date is in the past")

        if issues:
            stage = stage_by_id.get(deal.stage_id)
            funnel_name = pipeline_names.get(deal.pipeline_id, f"Pipeline {deal.pipeline_id}")
            owner = get_deal_owner_name(deal)
            non_conforming_with_sort_key.append(
                (
                    (funnel_name, stage.order_nr if stage else 0, owner),
                    NonConformingDeal(
                        funnel_name=funnel_name,
                        stage_name=stage.name if stage else "",
                        deal_id=deal.id,
                        deal_title=deal.title,
                        deal_owner=owner,
                        issues=issues,
                    ),
                )
            )

    return [nc for _, nc in sorted(non_conforming_with_sort_key, key=lambda x: x[0])]


async def _fetch_one_activities_count_async(
    client: httpx.AsyncClient,
    token: str,
    deal_id: int,
    sem: asyncio.Semaphore,
    max_retries: int,
) -> tuple[int, int]:
    """Fetch activity count for one deal with bounded concurrency and 429 backoff."""
    delay = 1.0
    response: httpx.Response | None = None

    for _ in range(max_retries + 1):
        async with sem:
            response = await client.get(
                f"{PIPEDRIVE_BASE_URL}/deals/{deal_id}/activities",
                params={"api_token": token, "start": 0, "limit": 500},
                timeout=30.0,
            )

        if response.status_code != 429:
            response.raise_for_status()
            payload = ActivitiesResponse.model_validate(response.json())
            return deal_id, len(payload.data or [])

        retry_after = float(response.headers.get("Retry-After", delay))
        await asyncio.sleep(retry_after)
        delay *= 2

    assert response is not None
    raise httpx.HTTPStatusError(
        f"429 Too Many Requests after {max_retries + 1} attempts for deal {deal_id}",
        request=response.request,
        response=response,
    )


async def fetch_all_activities_counts_async(
    token: str,
    deal_ids: list[int],
    concurrency: int = ACTIVITIES_CONCURRENCY,
    max_retries: int = ACTIVITIES_MAX_RETRIES,
) -> dict[int, int]:
    """Fetch activity counts for all deals concurrently with bounded concurrency and 429 backoff."""
    sem = asyncio.Semaphore(concurrency)
    async with httpx.AsyncClient() as client:
        results = await asyncio.gather(
            *(
                _fetch_one_activities_count_async(
                    client=client,
                    token=token,
                    deal_id=deal_id,
                    sem=sem,
                    max_retries=max_retries,
                )
                for deal_id in deal_ids
            )
        )
    return dict(results)


def compute_deals_check_result(
    client: Any,
    token: str,
    late_stages_count: int = 2,
) -> DealsCheckResult:
    """Compute deal quality metrics for open deals."""
    open_deals = fetch_open_deals(client=client, token=token)
    stages = fetch_stages(client=client, token=token)
    pipelines = fetch_pipelines(client=client, token=token)
    activities_count_by_deal: dict[int, int] = asyncio.run(
        fetch_all_activities_counts_async(
            token=token,
            deal_ids=[deal.id for deal in open_deals],
        )
    )

    last_stage_ids_by_pipeline = get_last_stage_ids_by_pipeline(
        stages=stages,
        late_stages_count=late_stages_count,
    )
    late_stage_deals = [
        deal
        for deal in open_deals
        if deal.pipeline_id is not None
        and deal.stage_id is not None
        and deal.pipeline_id in last_stage_ids_by_pipeline
        and deal.stage_id in last_stage_ids_by_pipeline[deal.pipeline_id]
    ]
    late_stage_deals_without_activities_count = sum(
        1 for deal in late_stage_deals if activities_count_by_deal.get(deal.id, 0) == 0
    )

    funnel_late_stage_stats = compute_funnel_late_stage_stats(
        open_deals=open_deals,
        stages=stages,
        pipelines=pipelines,
        late_stages_count=late_stages_count,
        activities_count_by_deal=activities_count_by_deal,
    )
    non_conforming_late_stage_deals = compute_non_conforming_late_stage_deals(
        open_deals=open_deals,
        stages=stages,
        pipelines=pipelines,
        late_stages_count=late_stages_count,
    )

    return DealsCheckResult(
        open_deals_count=len(open_deals),
        late_stage_deals_count=len(late_stage_deals),
        late_stage_deals_without_activities_count=late_stage_deals_without_activities_count,
        funnel_late_stage_stats=funnel_late_stage_stats,
        non_conforming_late_stage_deals=non_conforming_late_stage_deals,
    )
