"""Data models for Pipedrive API responses and deal checks."""

from pydantic import BaseModel, ConfigDict


class Deal(BaseModel):
    """Represents a Pipedrive deal with fields needed by this app."""

    model_config = ConfigDict(extra="ignore")

    id: int
    title: str
    stage_id: int | None = None
    pipeline_id: int | None = None
    probability: float | int | None = None
    expected_close_date: str | None = None
    owner_name: str | None = None
    user_id: dict[str, object] | None = None
    activities_count: int | None = None
    last_activity_date: str | None = None
    next_activity_date: str | None = None


class DealsResponse(BaseModel):
    """Represents the Pipedrive deals list response payload."""

    model_config = ConfigDict(extra="ignore")

    success: bool
    data: list[Deal] | None = None


class ActivitiesResponse(BaseModel):
    """Represents the Pipedrive activities response payload for a deal."""

    model_config = ConfigDict(extra="ignore")

    success: bool
    data: list[dict] | None = None


class Stage(BaseModel):
    """Represents a Pipedrive stage."""

    model_config = ConfigDict(extra="ignore")

    id: int
    pipeline_id: int
    name: str
    order_nr: int


class StagesResponse(BaseModel):
    """Represents the Pipedrive stages list response payload."""

    model_config = ConfigDict(extra="ignore")

    success: bool
    data: list[Stage] | None = None


class Pipeline(BaseModel):
    """Represents a Pipedrive pipeline (funnel)."""

    model_config = ConfigDict(extra="ignore")

    id: int
    name: str


class PipelinesResponse(BaseModel):
    """Represents the Pipedrive pipelines list response payload."""

    model_config = ConfigDict(extra="ignore")

    success: bool
    data: list[Pipeline] | None = None


class FunnelLateStageStats(BaseModel):
    """Stats for open deals in the selected late stages of one funnel."""

    funnel_name: str
    open_deals_in_late_stages_count: int
    deals_without_probability_percentage: float
    deals_without_expected_close_date_percentage: float
    deals_with_past_expected_close_date_percentage: float
    deals_without_activities_with_future_expected_close_date_percentage: float


class NonConformingDeal(BaseModel):
    """Represents a late-stage open deal that does not pass quality checks."""

    funnel_name: str
    stage_name: str
    deal_id: int
    deal_title: str
    deal_owner: str
    probability: float | int | None
    issues: list[str]


class DealsCheckResult(BaseModel):
    """Aggregated result of open deals with and without activities."""

    open_deals_count: int
    late_stage_deals_count: int
    late_stage_deals_without_activities_count: int
    funnel_late_stage_stats: list[FunnelLateStageStats]
    non_conforming_late_stage_deals: list[NonConformingDeal]

    @property
    def late_stage_deals_without_activities_percentage(self) -> float:
        """Compute percentage of late-stage open deals with no activities."""
        if self.late_stage_deals_count == 0:
            return 0.0
        return (self.late_stage_deals_without_activities_count / self.late_stage_deals_count) * 100
