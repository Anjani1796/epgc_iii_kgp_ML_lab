# Data dictionary (local)

## documents
Immutable registry of uploaded/seeded files. Unique `(document_id, version)`. Status: UPLOADED, READY, QUARANTINED, FAILED, DELETED.

## document_pages
Extracted text per page/section with parser version.

## chunks
Retrieval units with `embedding` (float32 bytes), `access_group`, `country`, `active` flag. Stable `chunk_id` from document/version/section/ordinal.

## plans / customers / subscriptions / roaming_purchases / app_events
Synthetic telecom operational facts. No real PII.

## daily_roaming_sales
Gold daily rollup. Monthly unique customers must be computed from purchase facts, not summed daily uniques.

## traces / feedback
Chat observability and user ratings (no raw sensitive text by default).
