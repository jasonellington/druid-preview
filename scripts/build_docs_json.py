#!/usr/bin/env python3
"""Merge generated navigation into docs.json. Run from preview repo root."""
import json
from pathlib import Path

PREVIEW = Path(__file__).resolve().parents[1]
docs = json.loads((PREVIEW / "docs.json").read_text())
nav = json.loads((PREVIEW / "scripts" / "generated-navigation.json").read_text())

docs["name"] = "Apache Druid"
docs["description"] = "A fast analytical database"
docs["theme"] = "luma"
docs["version"] = 2
docs["colors"] = {
    "primary": "#29B5E8",
    "light": "#5CC9F0",
    "dark": "#1A8DB8",
}
docs["favicon"] = "/favicon.png"
docs["logo"] = {
    "light": "/logo/druid.png",
    "dark": "/logo/druid.png",
    "href": "https://druid.apache.org",
}
docs["seo"] = {"metatags": {"robots": "noindex"}}
docs["contextual"] = {
    "options": ["copy", "view", "chatgpt", "claude", "cursor", "mcp"]
}
docs["navbar"] = {
    "links": [
        {"label": "Downloads", "href": "https://druid.apache.org/downloads"},
        {"label": "Community", "href": "https://druid.apache.org/community/"},
        {"label": "GitHub", "href": "https://github.com/apache/druid"},
    ]
}
docs["footer"] = {
    "socials": {
        "github": "https://github.com/apache/druid",
        "slack": "https://druid.apache.org/community/join-slack",
    }
}
docs["redirects"] = [
    {"source": "/docs/latest/:path*", "destination": "/:path*"},
]
HTTP_API_PAGES = [
    "api-reference/sql-api",
    "api-reference/sql-ingestion-api",
    "api-reference/json-querying-api",
    "api-reference/tasks-api",
    "api-reference/supervisor-api",
    "api-reference/retention-rules-api",
    "api-reference/data-management-api",
    "api-reference/automatic-compaction-api",
    "api-reference/lookups-api",
    "api-reference/service-status-api",
    "api-reference/dynamic-configuration-api",
    "api-reference/legacy-metadata-api",
]

for tab in nav:
    if tab.get("tab") == "API reference":
        for grp in tab.get("groups", []):
            if grp.get("group") == "API reference":
                grp["pages"] = [
                    "api-reference/api-reference",
                    {"group": "HTTP API guides", "pages": HTTP_API_PAGES},
                    {
                        "group": "HTTP API playground",
                        "openapi": "openapi/druid-api.json",
                    },
                ]
    if tab.get("tab") == "Configuration":
        for grp in tab.get("groups", []):
            if grp.get("group") == "Configuration":
                grp["pages"].extend(
                    [
                        "configuration/human-readable-byte",
                        "configuration/human-readable-duration",
                    ]
                )
    if tab.get("tab") == "Design":
        for grp in tab.get("groups", []):
            if grp.get("group") == "Design":
                grp["pages"].append("design/indexing-service")
    if tab.get("tab") == "Ingestion":
        for grp in tab.get("groups", []):
            if grp.get("group") == "Ingestion":
                grp["pages"].append(
                    {
                        "group": "Legacy ingestion",
                        "pages": [
                            "ingestion/hadoop",
                            "ingestion/native-batch-firehose",
                            "ingestion/native-batch-simple-task",
                            "ingestion/standalone-realtime",
                            "ingestion/tranquility",
                        ],
                    }
                )
    if tab.get("tab") == "Querying":
        for grp in tab.get("groups", []):
            if grp.get("group") == "Querying":
                grp["pages"].extend(["querying/hll-old", "querying/select-query"])
    if tab.get("tab") == "Getting started":
        for grp in tab.get("groups", []):
            if grp.get("group") == "Getting started":
                grp["pages"].append(
                    {
                        "group": "Additional tutorials",
                        "pages": [
                            "tutorials/tutorial-batch",
                            "tutorials/tutorial-batch-native",
                            "tutorials/tutorial-sql-null",
                        ],
                    }
                )
    if tab.get("tab") == "Operations":
        for grp in tab.get("groups", []):
            if grp.get("group") == "Operations":
                grp["pages"].extend(["operations/auth", "operations/kubernetes"])

docs["navigation"] = {
    "tabs": [{"tab": "Home", "pages": ["index"]}] + nav,
}
docs["api"] = {
    "mdx": {
        "server": "http://localhost:8888",
    }
}

(PREVIEW / "docs.json").write_text(json.dumps(docs, indent=2) + "\n")
print("Updated docs.json")