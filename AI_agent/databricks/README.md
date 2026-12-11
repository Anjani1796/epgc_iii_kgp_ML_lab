# Databricks deployment (optional, unverified)

This folder is a **stub**. No Databricks workspace was used in the local demo build.

Intended mapping when a workspace is available:

- Bronze/Silver/Gold → Delta tables on UC Volumes or S3
- Vector index → Databricks Vector Search Delta Sync
- Analytics → Genie over curated gold tables
- Serving → Model Serving / Agent Bricks if available, else custom LangGraph on supported runtime
- Jobs → Lakeflow Jobs for ingestion

Before implementing cloud calls: verify installed SDK signatures and current workspace capabilities. Mark any cloud steps as unverified until executed.
