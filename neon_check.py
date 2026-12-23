"""Read-only verification of the DecisionOS Neon target. Never request passwords."""

import json
import os
import sys
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ORG = "org-misty-haze-65799323"
PROJECT = "gentle-brook-54827574"
BRANCH = "br-blue-sound-binpk2ig"


def get(path):
    request = Request(
        f"https://console.neon.tech/api/v2/projects/{PROJECT}{path}",
        headers={"Authorization": "Bearer " + os.environ["NEON_API_KEY"]},
    )
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def verify(fetch=get):
    project = fetch("")["project"]
    if project["id"] != PROJECT or project.get("org_id") != ORG:
        raise ValueError("Unverified organization or project")
    branch = fetch(f"/branches/{BRANCH}")["branch"]
    if branch["id"] != BRANCH or branch["project_id"] != PROJECT:
        raise ValueError("Branch mismatch")
    endpoints = fetch("/endpoints")["endpoints"]
    return [
        e["host"]
        for e in endpoints
        if e["branch_id"] == BRANCH
        and e["type"] == "read_write"
        and e["project_id"] == PROJECT
    ]


if __name__ == "__main__":
    if not os.getenv("NEON_API_KEY"):
        sys.exit("NEON_API_KEY is not bound in this runtime.")
    try:
        hosts = verify()
    except HTTPError as exc:
        sys.exit(f"Neon returned HTTP {exc.code}.")
    except (URLError, KeyError, ValueError):
        sys.exit("Cannot verify the target. No database changes made.")
    if len(hosts) != 1:
        sys.exit("Expected a single read-write endpoint on the verified branch.")
    print("Verified", ORG, PROJECT, BRANCH, hosts[0])
