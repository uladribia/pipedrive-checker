"""Typer CLI entrypoint for Pipedrive deals checks."""

from importlib.metadata import version as package_version

import httpx
import typer
from rich.console import Console
from rich.table import Table

from pipedrive_checker.logging_config import configure_logging
from pipedrive_checker.models import DealsCheckResult
from pipedrive_checker.service import compute_deals_check_result, get_api_token

app = typer.Typer(help="Pipedrive checker CLI")
console = Console(width=160)
logger = configure_logging()


def _version_callback(value: bool) -> None:
    if value:
        console.print(package_version("pipedrive-checker"))
        raise typer.Exit()


def _build_summary_table(result: DealsCheckResult, stages: int) -> Table:
    """Build the top-level summary table scoped to the selected late stages."""
    table = Table(title="Pipedrive Deals Check")
    table.add_column("Metric", style="cyan", no_wrap=True)
    table.add_column("Value", style="magenta")
    table.add_row("Open deals (total)", str(result.open_deals_count))
    table.add_row(
        f"Open deals in last {stages} stages",
        str(result.late_stage_deals_count),
    )
    table.add_row(
        f"Open deals in last {stages} stages with no activities",
        str(result.late_stage_deals_without_activities_count),
    )
    table.add_row(
        "% of late-stage deals with no activities",
        f"{result.late_stage_deals_without_activities_percentage:.2f}%",
    )
    return table


def _build_funnel_table(result: DealsCheckResult, stages: int) -> Table:
    """Build the per-funnel late-stage metrics table."""
    table = Table(title="Late-stage Open Deals by Funnel")
    table.add_column("Funnel", style="cyan")
    table.add_column(f"Open deals in last {stages} stages", justify="right")
    table.add_column("% without probability", justify="right")
    table.add_column("% without expected close date", justify="right", no_wrap=True)
    table.add_column("% with past expected close date", justify="right", no_wrap=True)
    table.add_column(
        "% without activities with future expected close date",
        justify="right",
        no_wrap=True,
    )
    for stats in result.funnel_late_stage_stats:
        table.add_row(
            stats.funnel_name,
            str(stats.open_deals_in_late_stages_count),
            f"{stats.deals_without_probability_percentage:.2f}%",
            f"{stats.deals_without_expected_close_date_percentage:.2f}%",
            f"{stats.deals_with_past_expected_close_date_percentage:.2f}%",
            f"{stats.deals_without_activities_with_future_expected_close_date_percentage:.2f}%",
        )
    return table


def _build_extended_table(result: DealsCheckResult) -> Table:
    """Build the non-conforming deals detail table."""
    table = Table(title="Non-conforming Late-stage Deals (Extended)")
    table.add_column("Funnel", style="cyan")
    table.add_column("Stage", style="cyan")
    table.add_column("Owner")
    table.add_column("Probability", justify="right")
    table.add_column("Deal ID", justify="right")
    table.add_column("Deal title")
    table.add_column("Issues")
    for deal in result.non_conforming_late_stage_deals:
        probability = f"{int(deal.probability)}%" if deal.probability is not None else "—"
        table.add_row(
            deal.funnel_name,
            deal.stage_name,
            deal.deal_owner,
            probability,
            str(deal.deal_id),
            deal.deal_title,
            "; ".join(deal.issues),
        )
    return table


@app.callback()
def main(
    version: bool = typer.Option(
        None,
        "--version",
        callback=_version_callback,
        is_eager=True,
        help="Show version and exit.",
    ),
) -> None:
    """Pipedrive checker CLI."""


@app.command("deals_check")
def deals_check(
    extended: bool = typer.Option(
        False,
        "--extended",
        help="List all non-conforming late-stage deals by funnel.",
    ),
    stages: int = typer.Option(
        2,
        "--stages",
        min=1,
        help="Number of latest stages to include in funnel metrics.",
    ),
) -> None:
    """Output deal quality tables for open deals and late-stage funnel checks."""
    logger.info("deals_check started | extended=%s | stages=%s", extended, stages)

    try:
        token = get_api_token()
    except ValueError as error:
        logger.error("Missing token: %s", error)
        console.print(f"[red]{error}[/red]")
        raise typer.Exit(code=1) from error

    try:
        with httpx.Client() as client:
            result = compute_deals_check_result(
                client=client,
                token=token,
                late_stages_count=stages,
            )
    except ValueError as error:
        logger.error("Invalid stages configuration: %s", error)
        console.print(f"[red]{error}[/red]")
        raise typer.Exit(code=1) from error
    except httpx.HTTPError as error:
        logger.error("HTTP error while computing deals check: %s", error)
        console.print(f"[red]{error}[/red]")
        raise typer.Exit(code=1) from error

    console.print(_build_summary_table(result, stages))
    console.print(_build_funnel_table(result, stages))
    if extended:
        console.print(_build_extended_table(result))

    logger.info(
        "deals_check finished | stages=%s | open_deals=%s | late_stage=%s "
        "| late_stage_without_activities=%s | non_conforming=%s",
        stages,
        result.open_deals_count,
        result.late_stage_deals_count,
        result.late_stage_deals_without_activities_count,
        len(result.non_conforming_late_stage_deals),
    )


if __name__ == "__main__":
    app()
