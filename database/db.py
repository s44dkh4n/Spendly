"""SQLite helpers for Spendly.

Students implement these in Step 1 (database setup).
"""


def get_db():
    """Return a SQLite connection with row_factory = sqlite3.Row and
    foreign keys enabled."""
    raise NotImplementedError("Implement get_db in Step 1")


def init_db():
    """Create all tables using CREATE TABLE IF NOT EXISTS."""
    raise NotImplementedError("Implement init_db in Step 1")


def seed_db():
    """Insert sample data for development."""
    raise NotImplementedError("Implement seed_db in Step 1")
