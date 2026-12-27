# Database migration baseline

`0001_initial.sql` is the exact SQL DDL snapshot from the SQLAlchemy ORM-defined SQLite baseline. The running application automatically initializes a new empty database with `Base.metadata.create_all`.

Do not run this script against a populated database to modify its schema. For production, adopt Alembic and versioned additive migrations, validate on a backup first, and use a managed database.
