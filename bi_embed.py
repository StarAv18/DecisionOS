"""Microsoft public cloud, app-owns-data. No credentials in responses or logs."""

import os
from datetime import UTC, datetime
from uuid import UUID

import httpx
from fastapi import HTTPException

IDS = ("TENANT_ID", "CLIENT_ID", "WORKSPACE_ID", "REPORT_ID", "DATASET_ID")
ROOT = "https://api.powerbi.com/v1.0/myorg"


def embed(space):
    config = {k: os.getenv("POWERBI_" + k, "") for k in (*IDS, "CLIENT_SECRET")}
    if not all(config.values()):
        return {"status": "unconfigured"}
    if not space.email:
        return {"status": "sign_in"}
    try:
        tenant, client, workspace, report, dataset = (str(UUID(config[k])) for k in IDS)
    except ValueError:
        return {"status": "unconfigured"}
    try:
        with httpx.Client(timeout=10, follow_redirects=False) as http:
            auth = http.post(
                f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token",
                data={
                    "grant_type": "client_credentials",
                    "client_id": client,
                    "client_secret": config["CLIENT_SECRET"],
                    "scope": "https://analysis.windows.net/powerbi/api/.default",
                },
            )
            access = auth.raise_for_status().json()["access_token"]
            headers = {"Authorization": f"Bearer {access}"}
            metadata = (
                http.get(f"{ROOT}/groups/{workspace}/reports/{report}", headers=headers)
                .raise_for_status()
                .json()
            )
            if (
                metadata["id"].lower() != report
                or metadata["datasetId"].lower() != dataset
            ):
                raise ValueError("Mismatched report")
            token = (
                http.post(
                    f"{ROOT}/GenerateToken",
                    headers=headers,
                    json={
                        "reports": [{"id": report, "allowEdit": False}],
                        "datasets": [{"id": dataset}],
                        "identities": [
                            {
                                "username": f"{space.id}-{space.version}",
                                "roles": ["WorkspaceReader"],
                                "datasets": [dataset],
                            }
                        ],
                        "lifetimeInMinutes": 15,
                    },
                )
                .raise_for_status()
                .json()
            )
            expiry = datetime.fromisoformat(token["expiration"])
            if (
                not isinstance(token["token"], str)
                or not token["token"]
                or expiry <= datetime.now(UTC)
            ):
                raise ValueError("Invalid token")
            return {
                "status": "ready",
                "reportId": report,
                "embedUrl": f"https://app.powerbi.com/reportEmbed?reportId={report}&groupId={workspace}",
                "accessToken": token["token"],
                "expiration": expiry.isoformat(),
            }
    except (httpx.HTTPError, ValueError, TypeError, KeyError, AttributeError):
        raise HTTPException(
            502,
            "Power BI could not open this report. Check report access and configuration.",
        ) from None
