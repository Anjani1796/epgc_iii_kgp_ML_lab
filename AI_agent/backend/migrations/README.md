# Migrations

Local demo uses `SQLAlchemy` `create_all` via `init_db()` for fast setup.

For Postgres/pgvector production-shaped deploys, add Alembic revisions here (vector column + HNSW index after baseline exact search). Baseline schema is defined in `app/db/models.py`.
