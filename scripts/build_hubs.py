"""Generate a hub page for every tab (<section folder>/overview.mdx) and put it first in that tab.

Each hub has the tab's one-line description (copied from Druid's own docs or website; the
source is noted in SOURCES), a count of its pages, and one card per page or sub-group with
page counts computed from docs.json. Card text is the first sentence of each page.
Also writes snippets/sections.json (page -> tab, and per-tab counts) for the home page and
reader/sections.js (page -> tab) for the search filter chips. Re-run after any navigation change; it is idempotent.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs.json"

HUBS = {
    "Getting started": {
        "slug": "getting-started", "folder": "tutorials", "icon": "rocket",
        "description": "Apache® Druid is a real-time analytics database designed for fast slice-and-dice analytics (\"OLAP\" queries) on large data sets.",
        "source": "design/index.mdx",
    },
    "Design": {
        "slug": "design", "folder": "design", "icon": "sitemap",
        "description": "Druid has a distributed architecture that is designed to be cloud-friendly and easy to operate.",
        "source": "design/architecture.mdx",
    },
    "Ingestion": {
        "slug": "ingestion", "folder": "ingestion", "icon": "file-import",
        "description": "Loading data in Druid is called ingestion or indexing. When you ingest data into Druid, Druid reads the data from your source system and stores it in data files called segments.",
        "source": "ingestion/index.mdx",
    },
    "Querying": {
        "slug": "querying", "folder": "querying", "icon": "magnifying-glass",
        "description": "Apache® Druid supports two query languages: Druid SQL and native queries.",
        "source": "querying/sql.mdx",
    },
    "API reference": {
        "slug": "api-reference", "folder": "api-reference", "icon": "code", "title": "API overview",
        "description": "Developers and analysts can easily use the familiar SQL API for end-to-end data operations across ingestion, transformation, and querying.",
        "source": "https://druid.apache.org/ (Key Druid Features: SQL Support)",
    },
    "Configuration": {
        "slug": "configuration", "folder": "configuration", "icon": "gear",
        "description": "Druid implements an extension system that allows for adding functionality at runtime.",
        "source": "configuration/extensions.mdx",
    },
    "Operations": {
        "slug": "operations", "folder": "operations", "icon": "server",
        "description": "Automatic data services including continuous backup, automated recovery, and multi-node replication ensure high availability and durability.",
        "source": "https://druid.apache.org/ (Key Druid Features: Non-stop Reliability)",
    },
    "Release info": {
        "slug": "release-info", "folder": "release-info", "icon": "tag",
        "description": "The upgrade notes assume that you are upgrading from the Druid version that immediately precedes your target version.",
        "source": "release-info/upgrade-notes.mdx",
    },
}

GROUP_ICONS = [
    ("tutorial", "graduation-cap"), ("service", "server"), ("sql", "database"),
    ("concept", "lightbulb"), ("lookup", "book"), ("native query type", "list"),
    ("native query component", "puzzle-piece"), ("streaming", "bolt"), ("batch", "layer-group"),
    ("legacy", "box-archive"), ("compaction", "compress"), ("security", "shield-halved"),
    ("performance", "gauge-high"), ("monitoring", "chart-line"), ("misc", "toolbox"),
    ("extension", "puzzle-piece"), ("migration", "route"), ("playground", "play"),
    ("api", "code"), ("ingestion", "file-import"),
]

# Every card gets an icon so page cards match the group cards beside them.
PAGE_ICONS = {
    "api-reference/api-reference": "book-open",
    "configuration/index": "sliders",
    "configuration/extensions": "plug",
    "configuration/logging": "file-lines",
    "configuration/human-readable-byte": "hard-drive",
    "configuration/human-readable-duration": "clock",
    "design/architecture": "sitemap",
    "design/storage": "boxes-stacked",
    "design/segments": "table-cells",
    "design/deep-storage": "cloud",
    "design/metadata-storage": "database",
    "design/zookeeper": "circle-nodes",
    "design/indexing-service": "list-check",
    "ingestion/index": "file-import",
    "ingestion/ingestion-spec": "file-code",
    "ingestion/schema-design": "table-columns",
    "ingestion/concurrent-append-replace": "code-merge",
    "ingestion/faq": "circle-question",
    "data-management/index": "folder-tree",
    "data-management/update": "pen-to-square",
    "data-management/delete": "trash-can",
    "data-management/schema-changes": "arrows-rotate",
    "api-reference/automatic-compaction-api": "compress",
    "operations/web-console": "desktop",
    "operations/java": "mug-hot",
    "operations/durable-storage": "hard-drive",
    "operations/high-availability": "clone",
    "operations/rolling-updates": "arrows-spin",
    "operations/rule-configuration": "scale-balanced",
    "operations/migrate-from-firehose-ingestion": "fire",
    "operations/auth": "key",
    "operations/kubernetes": "dharmachakra",
    "development/overview": "laptop-code",
    "development/modules": "plug-circle-plus",
    "development/javascript": "code",
    "development/build": "hammer",
    "development/versioning": "code-branch",
    "development/docs-contribute": "pen-nib",
    "development/experimental": "flask",
    "querying/querying": "file-code",
    "querying/query-processing": "gears",
    "querying/projections": "table",
    "querying/query-execution": "forward-fast",
    "querying/dart": "bullseye",
    "querying/troubleshooting": "wrench",
    "querying/hll-old": "calculator",
    "querying/select-query": "arrow-pointer",
    "release-info/release-notes": "newspaper",
    "release-info/upgrade-notes": "circle-up",
    "misc/papers-and-talks": "scroll",
    "design/index": "book-open",
    "tutorials/index": "rocket",
    "operations/single-server": "server",
    "tutorials/docker": "docker",
    "tutorials/cluster": "network-wired",
    "tutorials/tutorial-sketches-theta": "chart-pie",
    "tutorials/tutorial-jdbc": "plug",
}

# Hand-written card text, 40 to 70 characters, so cards in a row stay the same size.
CARD_TEXT = {
    "/api-reference/api-reference": "An index of Druid's HTTP and Java APIs.",
    "/api-reference/sql-api": "Guides to the SQL, ingestion, task and status APIs.",
    "/api-reference/druid-sql/submit-a-query-query-from-historicals": "Build and send any of 112 requests right from the docs.",
    "/configuration/index": "Every configuration property for each Druid service.",
    "/configuration/extensions": "Load core and community extensions at runtime.",
    "/configuration/logging": "Configure the logs Druid services write with Log4j2.",
    "/configuration/human-readable-byte": "Write byte sizes like 10MiB in configuration values.",
    "/configuration/human-readable-duration": "Write timeouts like 30s or PT5M in supported settings.",
    "/development/extensions-core/approximate-histograms": "Extensions that ship with Druid, from Avro to Kafka.",
    "/development/extensions-contrib/aliyun-oss-extensions": "Extensions maintained by the Druid community.",
    "/design/architecture": "How Druid's services, storage and dependencies fit together.",
    "/design/coordinator": "Coordinator, Overlord, Broker, Router, Historical and more.",
    "/design/storage": "How datasources map to segments on disk and in deep storage.",
    "/design/segments": "The time-partitioned files that hold Druid data and indexes.",
    "/design/deep-storage": "Where segments live long term: S3, HDFS, GCS or local disk.",
    "/design/metadata-storage": "The database that tracks segments, tasks and configuration.",
    "/design/zookeeper": "How Druid uses ZooKeeper to manage current cluster state.",
    "/design/indexing-service": "The services that run ingestion tasks across the cluster.",
    "/ingestion/index": "How Druid reads from your sources and writes segments.",
    "/ingestion/data-formats": "Input formats, sources, schema model, rollup and partitioning.",
    "/multi-stage-query/index": "Load data with INSERT and REPLACE using the multi-stage engine.",
    "/ingestion/streaming": "Ingest continuously from Apache Kafka and Amazon Kinesis.",
    "/ingestion/native-batch": "Load batch data with a JSON ingestion spec.",
    "/ingestion/ingestion-spec": "Every field in an ingestion spec, from dataSchema to tuning.",
    "/ingestion/schema-design": "Model your data for Druid, coming from relational or time series.",
    "/ingestion/concurrent-append-replace": "Replace data in an interval while new data still streams in.",
    "/ingestion/faq": "Fixes for common problems when data doesn't load as expected.",
    "/ingestion/hadoop": "Hadoop-based, firehose and other older ingestion methods.",
    "/data-management/index": "Update, delete, compact and change the schema of stored data.",
    "/data-management/update": "Overwrite or reindex existing data for a time range.",
    "/data-management/delete": "Drop time ranges, specific records or whole tables.",
    "/data-management/schema-changes": "Give new data a new schema without rewriting existing data.",
    "/data-management/compaction": "Merge small segments and reindex data, manually or automatically.",
    "/api-reference/automatic-compaction-api": "Check and configure automatic compaction through the API.",
    "/operations/web-console": "Load data, run SQL and manage tasks and segments in the browser.",
    "/operations/java": "Druid runs on Java 25; pick an OpenJDK-based distribution.",
    "/operations/durable-storage": "Intermediate storage for deep storage queries and SQL ingestion.",
    "/operations/security-overview": "Authentication, authorization, LDAP, TLS and password providers.",
    "/operations/basic-cluster-tuning": "Size services, tune segments and balance mixed workloads.",
    "/operations/request-logging": "Request logs, metrics and alerts for a running cluster.",
    "/operations/high-availability": "Run ZooKeeper, the metadata store and services with failover.",
    "/operations/rolling-updates": "Upgrade a cluster with no downtime, one service at a time.",
    "/operations/rule-configuration": "Load, retain and drop data automatically with retention rules.",
    "/operations/migrate-from-firehose-ingestion": "Replace firehose ingestion specs, removed in Druid 26.0.",
    "/operations/dump-segment": "Tools to inspect segments, reset a cluster and migrate metadata.",
    "/operations/auth": "Configure authenticators, authorizers and escalators for Druid.",
    "/operations/kubernetes": "Run Druid on Kubernetes with druid-operator, even without ZooKeeper.",
    "/development/overview": "A tour of Druid's codebase for contributors.",
    "/development/modules": "Add functionality to Druid by writing your own extension.",
    "/development/javascript": "Write aggregators, filters and other functions in JavaScript.",
    "/development/build": "Build Druid and its distribution from source with Maven.",
    "/development/versioning": "What major, minor and patch versions mean for compatibility.",
    "/development/docs-contribute": "Propose a change to the Druid docs on GitHub.",
    "/development/experimental": "What experimental status means and how features graduate.",
    "/querying/sql": "Syntax, functions, data types, query context and JDBC.",
    "/querying/querying": "Query Druid with JSON over HTTP, alongside or instead of SQL.",
    "/querying/query-processing": "How the Broker distributes a query and merges the results.",
    "/querying/projections": "Experimental pre-aggregations stored in segments for faster queries.",
    "/querying/query-execution": "How Druid runs native and SQL queries against each datasource.",
    "/querying/dart": "An experimental engine that runs SQL on Brokers and Historicals.",
    "/querying/troubleshooting": "Identify and resolve issues that affect query execution.",
    "/querying/datasource": "Datasources, joins, lookups, arrays, nested columns and caching.",
    "/querying/timeseriesquery": "Timeseries, TopN, GroupBy, Scan, Search and metadata queries.",
    "/querying/filters": "Filters, aggregations, granularities, expressions and more.",
    "/querying/hll-old": "Estimate distinct counts with HyperLogLog aggregators.",
    "/querying/select-query": "Removed in Druid 0.17.0 and replaced by the Scan query.",
    "/release-info/release-notes": "What's new in Druid 39.0.0, including breaking changes.",
    "/release-info/upgrade-notes": "What to change when you upgrade from the previous version.",
    "/release-info/migration-guide": "Guides for arrays, front-coded dictionaries, subquery limits and nulls.",
    "/misc/papers-and-talks": "Papers and talks on Druid's architecture and design.",
    "/design/index": "What Druid is, when to use it, and common use cases.",
    "/tutorials/index": "Install Druid on your machine and load and query data.",
    "/operations/single-server": "Run every Druid service on one machine with bin/start-druid.",
    "/tutorials/docker": "Run Druid on one machine with Docker and Docker Compose.",
    "/tutorials/cluster": "Deploy Druid as a scalable, fault-tolerant cluster.",
    "/tutorials/tutorial-msq-extern": "Load files and Kafka streams, with rollup and transforms.",
    "/tutorials/tutorial-retention": "Retain, append, update, compact and delete data.",
    "/tutorials/tutorial-query": "Query with SQL, unnest arrays and query from deep storage.",
    "/tutorials/tutorial-sketches-theta": "Count unique users and overlaps with Theta sketches.",
    "/tutorials/tutorial-jdbc": "Connect to Druid from Java with the JDBC driver.",
    "/tutorials/tutorial-kerberos-hadoop": "Use HDFS secured with Kerberos as deep storage.",
    "/tutorials/tutorial-batch": "Load files natively and work with SQL null values.",
}

API_OVERVIEW = """
## Connect to Druid

Every Druid service answers HTTP. In the API guides, `http://ROUTER_IP:ROUTER_PORT` is a placeholder for your Router service address and port; for quickstart deployments use `http://localhost:8888`.

| Topic | What to know | Where it is documented |
| --- | --- | --- |
| Local quickstart | Send requests to the Router at `http://localhost:8888`. | [Local quickstart](/tutorials/index) |
| Your cluster | Send requests to the Router at `http://ROUTER_IP:ROUTER_PORT`; it routes each request to the right service. | [Router service](/design/router) |
| Direct service ports | Local configuration: Coordinator and Overlord `8081`, Router `8888`, Broker `8082`, Historical `8083`, Middle Manager `8091`. | [Service status API](/api-reference/service-status-api) |
| Authentication | None by default. With the `druid-basic-security` extension, send HTTP Basic credentials for a Druid user. Kerberos and pac4j are separate extensions. | [User authentication and authorization](/operations/security-user-auth), [Basic security](/development/extensions-core/druid-basic-security) |
| Errors | Query failures return a JSON error object with an error code, message and class; SQL responses can be truncated midstream. | [Query errors](/querying/querying#query-errors), [Druid SQL API](/api-reference/sql-api#client-side-error-handling-and-truncated-responses) |
| Paging results | Queries from deep storage return results in pages; request one with the `page` parameter. | [Get query results](/api-reference/sql-api#get-query-results) |
| Cancellation | Cancel SQL and native queries by query ID. | [Query cancellation](/querying/querying#query-cancellation) |
| Priority and laning | Set `priority` and `lane` in the query context to share resources between workloads. | [Query context reference](/querying/query-context-reference#priority), [Mixed workloads](/operations/mixed-workloads) |
| Java clients | Connect over JDBC with the Druid JDBC driver or the Avatica driver. | [Druid JDBC driver](/querying/sql-jdbc), [Avatica JDBC driver](/querying/sql-jdbc-avatica) |

Druid does not document webhooks or request rate limits, so this site has no pages for them.
"""


def frontmatter(rel):
    path = ROOT / f"{rel}.mdx"
    if not path.exists():
        return {}, ""
    text = path.read_text()
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        return {}, text
    fm = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        fm[k.strip()] = v.strip().strip('"').strip("'")
    return fm, m.group(2)


def page_title(rel):
    fm, _ = frontmatter(rel)
    return fm.get("sidebarTitle") or fm.get("title") or rel.split("/")[-1]


def first_sentence(rel):
    _, body = frontmatter(rel)
    para = []
    for line in body.splitlines():
        s = line.strip()
        if not s:
            if para:
                break
            continue
        if s.startswith(("<", "{", "|", "#", "import ", "```", "-", "*", "!", ">")) and not para:
            continue
        para.append(s)
    text = " ".join(para)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\{/\*.*?\*/\}", "", text)
    m = re.match(r"(.{20,}?[.!?])(\s|$)", text)
    sentence = m.group(1) if m else text
    return sentence if 0 < len(sentence) <= 220 else ""


def summary(rel):
    """The page's first sentence, or its frontmatter description when the first sentence is
    missing or still holds release-template placeholders ({{DRUIDVERSION}}, $NUMBER_...)."""
    sentence = first_sentence(rel)
    if sentence and not re.search(r"\{\{|\$[A-Z_]{3,}", sentence):
        return sentence
    return frontmatter(rel)[0].get("description", "")


def flatten(node):
    if isinstance(node, str):
        return [node]
    out = []
    for child in node.get("pages", []):
        out += flatten(child)
    return out


def op_count(node):
    """Operations listed explicitly under an OpenAPI group ('METHOD /path' entries)."""
    return sum(1 for p in flatten(node) if re.match(r"^(GET|POST|PUT|DELETE|PATCH) /", p))


def icon_for(name):
    low = name.lower()
    return next((icon for key, icon in GROUP_ICONS if key in low), "folder-open")


def card(title, href, body, icon=None):
    body = CARD_TEXT.get(href, body)
    attrs = f'title="{title}" href="{href}"' + (f' icon="{icon}"' if icon else "")
    return f"  <Card {attrs}>\n    {body}\n  </Card>" if body else f"  <Card {attrs} />"


def first_href(node):
    for p in flatten(node):
        if re.match(r"^(GET|POST|PUT|DELETE|PATCH) /", p):
            return None
        return "/" + p
    return None


def build_hub(tab, meta, hub_rel):
    groups = tab["groups"]
    pages = [p for g in groups for p in flatten(g) if p != hub_rel and not re.match(r"^[A-Z]+ /", p)]
    unique = list(dict.fromkeys(pages))
    ops = sum(op_count(g) for g in groups)
    lines = [
        "---",
        f'title: {json.dumps(meta.get("title", tab["tab"]), ensure_ascii=False)}',
        'sidebarTitle: "' + ("API overview" if meta["slug"] == "api-reference" else "Overview") + '"',
        f'description: {json.dumps(meta["description"], ensure_ascii=False)}',
        f'icon: "{meta["icon"]}"',
        "---",
        "",
        "{/* Generated by scripts/build_hubs.py from docs.json. Edit the script, not this file. */}",
        "",
        f'<p className="druid-hub-count">{len(unique)} pages'
        + (f" and {ops} API operations" if ops else "")
        + f' in {tab["tab"]}</p>',
        "",
    ]
    if meta["slug"] == "api-reference":
        lines.append(API_OVERVIEW)
    for g in groups:
        cards = []
        direct = [c for c in g.get("pages", []) if isinstance(c, str) and c != hub_rel]
        many = len(direct) > 12
        if many:
            cards.append(card(f"All {g['group'].lower()}", "/" + direct[0],
                              f"{len(direct)} pages, starting with {page_title(direct[0])}.", icon_for(g["group"])))
        for child in g.get("pages", []):
            if isinstance(child, str):
                if child == hub_rel or many:
                    continue
                cards.append(card(page_title(child), "/" + child, summary(child), PAGE_ICONS.get(child, "file-lines")))
            else:
                n_ops = op_count(child)
                n_pages = len(set(flatten(child))) - n_ops
                href = first_href(child)
                if n_ops:
                    sub = [c for c in child.get("pages", []) if isinstance(c, dict)]
                    body = f"{n_ops} operations in {len(sub)} groups, each with a request builder."
                    href = "/api-reference/druid-sql/submit-a-query-query-from-historicals"
                else:
                    body = f"{n_pages} page{'' if n_pages == 1 else 's'}, starting with {page_title(flatten(child)[0])}."
                cards.append(card(child["group"], href, body, icon_for(child["group"])))
        if not cards:
            continue
        # One card spans the row and two or four split it in half, so no card sits alone beside
        # empty columns. custom.css widens a lone last card in larger groups.
        cols = 1 if len(cards) == 1 else 2 if len(cards) in (2, 4) else 3
        lines += [f"## {g['group']}", "", f"<Columns cols={{{cols}}}>", *cards, "</Columns>", ""]
    return "\n".join(lines).rstrip() + "\n", len(unique), ops


def main():
    cfg = json.loads(DOCS.read_text())
    sections, counts = {}, {}
    for tab in cfg["navigation"]["tabs"]:
        name = tab["tab"]
        if name not in HUBS:
            continue
        meta = HUBS[name]
        hub_rel = f"{meta['folder']}/overview"
        first = tab["groups"][0]["pages"]
        first[:] = [p for p in first if not (isinstance(p, str) and p.startswith("overview/"))]
        if first[0] != hub_rel:
            first.insert(0, hub_rel)
        text, n_pages, n_ops = build_hub(tab, meta, hub_rel)
        (ROOT / f"{hub_rel}.mdx").write_text(text)
        counts[name] = {"slug": meta["slug"], "href": "/" + hub_rel, "pages": n_pages, "operations": n_ops,
                        "description": meta["description"], "icon": meta["icon"]}
        for g in tab["groups"]:
            for p in flatten(g):
                if not re.match(r"^[A-Z]+ /", p):
                    sections.setdefault("/" + p, name)
    # The API reference index page carries the source's own label for it.
    api = ROOT / "api-reference" / "api-reference.mdx"
    api.write_text(api.read_text().replace("sidebarTitle: Overview", "sidebarTitle: API reference", 1))
    DOCS.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    snippets = ROOT / "snippets"
    snippets.mkdir(exist_ok=True)
    (snippets / "sections.json").write_text(json.dumps({"tabs": counts, "pages": sections}, indent=2, ensure_ascii=False) + "\n")
    (ROOT / "reader" / "sections.js").write_text(
        "// Generated by scripts/build_hubs.py: page path -> docs section, for the search filter chips.\n"
        "window.__DRUID_SECTIONS__ = " + json.dumps({"pages": sections}, ensure_ascii=False, separators=(",", ":")) + ";\n")
    for name, c in counts.items():
        print(f"{name:16} {c['pages']:4} pages {c['operations']:4} ops")


if __name__ == "__main__":
    main()
