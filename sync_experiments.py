"""Sync OneDrive experiment folders into Notion databases.

The script looks inside the ``R&D_2`` folder in OneDrive and creates one
database per area (``DISC_2``, ``FLOT_2`` and ``ANAL_2``) inside the given
Notion page. Each experiment folder becomes a row in its corresponding
database.

Required environment variables (can be supplied via a ``.env`` file):

``GRAPH_TOKEN``
    OAuth access token for Microsoft Graph with permission to read the
    OneDrive files (e.g. ``Files.Read.All``).
``NOTION_TOKEN``
    Internal integration token from https://www.notion.so/my-integrations.
``NOTION_PARENT_PAGE``
    Identifier of the Notion page where the databases will be created. Share
    the page with the integration first and then copy the page ID from the
    URL.
"""

import os
import re
from typing import Dict, List

import requests
from dotenv import load_dotenv

load_dotenv()

GRAPH_BASE = "https://graph.microsoft.com/v1.0"


def get_children(path: str, token: str) -> List[Dict]:
    url = f"{GRAPH_BASE}/me/drive/root:/{path}:/children"
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.get(url, headers=headers)
    resp.raise_for_status()
    return resp.json().get("value", [])


def list_experiments(token: str) -> List[Dict]:
    experiments = []
    areas = ["DISC_2", "FLOT_2", "ANAL_2"]
    for area in areas:
        area_path = f"R&D_2/{area}"
        for item in get_children(area_path, token):
            if item.get("folder"):
                name = item["name"]
                match = re.match(r"EXP-(\d+)-([A-Z]+)", name)
                if not match:
                    continue
                _, operator = match.groups()
                exp_path = f"{area_path}/{name}"
                files = get_children(exp_path, token)
                report = next(
                    (
                        f
                        for f in files
                        if f["name"].lower().endswith(".doc")
                        or f["name"].lower().endswith(".docx")
                    ),
                    None,
                )
                start = item.get("createdDateTime")
                end = item.get("lastModifiedDateTime")
                report_url = report.get("webUrl") if report else None
                experiments.append({
                    "area": area,
                    "name": name,
                    "operator": operator,
                    "start": start,
                    "end": end,
                    "report": report_url,
                })
    return experiments


NOTION_BASE = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"


def notion_headers(token: str) -> Dict:
    return {
        "Authorization": f"Bearer {token}",
        "Notion-Version": NOTION_VERSION,
        "Content-Type": "application/json",
    }


def ensure_database(area: str, parent: str, token: str) -> str:
    # Check existing children for a database with same title
    headers = notion_headers(token)
    url = f"{NOTION_BASE}/blocks/{parent}/children?page_size=100"
    resp = requests.get(url, headers=headers)
    resp.raise_for_status()
    for child in resp.json().get("results", []):
        if child.get("type") == "child_database" and child["child_database"].get("title") == area:
            return child["id"]
    payload = {
        "parent": {"type": "page_id", "page_id": parent},
        "title": [{"type": "text", "text": {"content": area}}],
        "properties": {
            "Experiment": {"title": {}},
            "Operator": {"rich_text": {}},
            "Start": {"date": {}},
            "End": {"date": {}},
            "Conclusions": {"rich_text": {}},
            "Report": {"url": {}},
        },
    }
    resp = requests.post(f"{NOTION_BASE}/databases", headers=headers, json=payload)
    resp.raise_for_status()
    return resp.json()["id"]


def add_experiment(database_id: str, experiment: Dict, token: str) -> None:
    headers = notion_headers(token)
    payload = {
        "parent": {"database_id": database_id},
        "properties": {
            "Experiment": {"title": [{"text": {"content": experiment["name"]}}]},
            "Operator": {"rich_text": [{"text": {"content": experiment["operator"]}}]},
            "Start": {"date": {"start": experiment["start"]}},
            "End": {"date": {"start": experiment["end"]}},
            "Conclusions": {"rich_text": []},
            "Report": {"url": experiment["report"]},
        },
    }
    requests.post(f"{NOTION_BASE}/pages", headers=headers, json=payload)


def main() -> None:
    graph_token = os.environ["GRAPH_TOKEN"]
    notion_token = os.environ["NOTION_TOKEN"]
    notion_parent = os.environ["NOTION_PARENT_PAGE"]

    experiments = list_experiments(graph_token)
    db_cache: Dict[str, str] = {}
    for exp in experiments:
        area = exp["area"]
        if area not in db_cache:
            db_cache[area] = ensure_database(area, notion_parent, notion_token)
        add_experiment(db_cache[area], exp, notion_token)


if __name__ == "__main__":
    main()
