"""File Integrity Scanner: hash files, find duplicates, report on them.

The package never writes to, moves or deletes the files it scans. It only
reads them and stores what it learns in its own SQLite database.
"""

__version__ = "1.0.0"
