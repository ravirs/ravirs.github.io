# Ravi Sawant

I build data platforms for chip fabs, robots and AI agents.

I'm a software architect in San Jose. I've spent more than 15 years writing software for semiconductor equipment, from robot control to the Iceberg lakehouse I work on now.

On my own time I build smaller versions of the systems I depend on, to see where they break.

[Website](https://ravirs.github.io) · [LinkedIn](https://www.linkedin.com/in/ravindra-sawant-7164193/)

## Selected projects

**[RoboLake](https://github.com/ravirs/robolake)** ([demo](https://ravirs.github.io/robolake/))  
Checks robot recordings before they are used for training. In the sample data, one camera runs 40 ms behind the arm. RoboLake holds that recording back and publishes a corrected version.  
*Python, SQLite*

**[NYC Mobility & Health Lakehouse](https://github.com/ravirs/nyc-mobility-health-lakehouse)** ([demo](https://ravirs.github.io/nyc-mobility-health-lakehouse/demo/))  
A Databricks platform that asks whether New Yorkers can get to their medical care. The taxi data is public and the patient data is synthetic. The two meet only in anonymized tables.  
*Databricks, Unity Catalog, Terraform*

**[Enterprise MCP Gateway](https://github.com/ravirs/enterprise-mcp-gateway)** ([demo](https://ravirs.github.io/enterprise-mcp-gateway/))  
Sits between AI agents and the tools they call. It checks who is asking, applies the access rules and logs the call. If a tool changes after approval, it is blocked until someone reviews it.  
*Python, Postgres, Redis*

**[Autonomous Data Engineer](https://github.com/ravirs/autonomous-data-engineer)** ([demo](https://ravirs.github.io/autonomous-data-engineer/))  
Repairs a broken pipeline on a copy of the data, then asks a person to approve the fix. The test bench is done. The agent has not run on a live model yet.  
*Dagster, dbt, DuckDB, Postgres*

**[Floe](https://github.com/ravirs/floe)** ([demo](https://ravirs.github.io/floe/))  
A small Iceberg-style table format. When two writers commit at once, one wins and the other can rebase without losing its rows.  
*Python, Parquet, SQLite*

**[Watermark](https://github.com/ravirs/watermark)** ([demo](https://ravirs.github.io/watermark/))  
An event-time stream processor. I crashed it at seven different points, and each recovery matched an uninterrupted run.  
*Python, SQLite*

There are more on the [projects page](https://ravirs.github.io/projects.html), including my iPhone apps.

## How I use AI

Many of these projects were built with AI pair programmers, mostly Claude Code. The product decisions, architecture, review and verification are mine: I write the requirements, read the code, run the tests and break things on purpose.
