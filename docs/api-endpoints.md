---
description: Pipedrive API endpoints used by the CLI.
---

# API endpoints

## TL;DR

The CLI uses three Pipedrive v1 REST endpoints. No webhooks or write operations.

## Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/v1/deals` | GET | Fetch all open deals (paginated) |
| `/v1/stages` | GET | Fetch all pipeline stages |
| `/v1/pipelines` | GET | Fetch all pipelines (funnels) |

Base URL: `https://api.pipedrive.com/v1`

## Authentication

All requests include `api_token` as a query parameter.

## Pagination

The `/deals` endpoint is paginated with `start` and `limit` parameters (500 per page). The CLI follows `additional_data.pagination.more_items_in_collection` until all open deals are fetched.

The `/stages` and `/pipelines` endpoints return all records in a single response.

## Rate limits

The CLI does not implement rate limiting. Pipedrive allows 80 requests per 2 seconds per API token. A typical run makes 3 requests (deals + stages + pipelines), plus one extra per 500 deals beyond the first page.

## Reference

- [Pipedrive API docs](https://developers.pipedrive.com/docs/api/v1)
- [OpenAPI spec](https://developers.pipedrive.com/docs/api/v1/openapi.yaml)
