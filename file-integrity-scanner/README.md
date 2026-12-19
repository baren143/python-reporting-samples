# File Integrity Scanner

A small command-line tool that scans a folder, records a SHA-256 hash for every file in SQLite,
finds duplicate files and writes reports in JSON, CSV or plain text.

It **never changes, moves or deletes your files**. It only reads them.

- Python 3.11 or newer, Linux (also works on macOS and Windows)
- Standard library only; `pytest` is needed just to run the tests
- No cloud services, no network access

## Install

```bash
git clone <repo-url> file-integrity-scanner
cd file-integrity-scanner
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt               # only installs pytest
cp config.example.ini config.ini              # then edit if you like
```

## Usage

```bash
python scanner.py scan /home/user/data
python scanner.py scan /home/user/data --exclude cache,tmp
python scanner.py report --format json        # also: csv, txt
python scanner.py duplicates
```

More options:

| Option | What it does |
| --- | --- |
| `scan PATH --exclude a,b` | Skip folders with these names, on top of the config file's list |
| `scan PATH --exclude-ext .log,.tmp` | Skip these file extensions too |
| `scan PATH --full` | Re-hash every file, even ones that look unchanged |
| `report --format json\|csv\|txt` | Report format (default `txt`) |
| `report --output FILE` | Write to a chosen file; `--output -` prints to the screen |
| `--config FILE` | Use another config file (default: `./config.ini` if it exists) |
| `--db FILE` | Use another database file |
| `--log-level DEBUG` | Override the log level from the config |

Reports without `--output` go to the `report_dir` folder from the config, named `report-<date-time>.<format>`.

Exit codes: `0` success, `1` unexpected error, `2` bad path or bad config.

## Configuration

All settings live in `config.ini` (see `config.example.ini`). Relative paths are resolved from the config file's own folder, so nothing is tied to one machine.

| Section / key | Default | Meaning |
| --- | --- | --- |
| `storage.database` | `file_integrity.db` | SQLite file |
| `storage.report_dir` | `reports` | Where reports are written |
| `scan.exclude_dirs` | `.git, __pycache__` | Folder names skipped anywhere in the tree |
| `scan.exclude_extensions` | none | File extensions skipped |
| `scan.follow_symlinks` | `false` | Off by default so links can't cause loops or double counting |
| `scan.chunk_size_kb` | `1024` | Read size when hashing; large files are never loaded whole |
| `duplicates.ignore_empty_files` | `true` | Empty files all share one hash, so they are left out of duplicate lists |
| `logging.level` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL` |
| `logging.file` | none | Optional log file in addition to the screen |

## How it works

```
scanner.py                 entry point
file_integrity/
  cli.py                   argparse commands: scan, report, duplicates
  config.py                reads config.ini (configparser)
  scanner.py               recursive walk, incremental re-hashing, error handling
  hasher.py                chunked SHA-256
  database.py              SQLite schema and queries
  reports.py               JSON, CSV and TXT output
  models.py                small dataclasses shared by the modules
  logging_setup.py         log level and optional log file
tests/                     pytest suite
examples/                  example reports and the script that builds the demo data
```

**Scanning.** `os.walk` goes through the folder. Excluded folders are pruned so they are never entered.
For each file the tool stores path, name, size, modification time, SHA-256 and the time it was last scanned.

**Incremental rescans.** If a file's size and modification time match what is stored, it is not re-hashed;
only its "last scanned" time is updated. Changed and new files are hashed. Files that have disappeared from the
scanned folder have their database rows removed (the files themselves are of course never touched).
Use `--full` to force a complete re-hash.

**No duplicate records.** `path` is `UNIQUE` in the database and every write is an upsert, so each file has exactly one row however often you scan.

**Errors.** A file or folder that can't be read (permissions, file removed mid-scan, etc.) is logged, counted,
saved in the `scan_errors` table, and skipped. The scan carries on. Each scan runs in a transaction, so an
unexpected crash leaves the database as it was before that scan.

**Safety.** Files are opened read-only (`"rb"`). The tool's own database and log file are skipped if they sit inside the scanned folder.

**Duplicates.** Files with the same SHA-256 are grouped. Wasted storage for a group is `size × (copies − 1)`.

### Database tables

- `files`: path (unique), name, size, mtime, sha256, first_seen, last_scanned
- `scans`: one row per scan with its counters
- `scan_errors`: files or folders that couldn't be read in each scan

## Reports

Every report includes total files scanned, total storage size, number of duplicate groups,
total wasted storage and the list of duplicate files. See `examples/`:

- `example_report.json`
- `example_report.csv` (one row per duplicate file; the summary is on the `#` lines at the top)
- `example_report.txt`

To rebuild the examples yourself:

```bash
python examples/make_demo_data.py /tmp/demo/data
python scanner.py scan /tmp/demo/data --exclude cache,tmp
python scanner.py report --format txt --output -
```

## Tests

```bash
python -m pytest -v
```

The suite covers normal scanning, duplicate detection, empty folders, unreadable files and folders,
a 64 MB file (and that it is read in chunks), incremental rescans, database consistency, the
read-only guarantee and every command from the brief. One test uses real `chmod 000` permissions; it is
skipped when run as root, because root can read any file (a simulated permission error test covers that case).

## Limits

- A file changed without its size or modification time changing (rare, e.g. a tool that restores timestamps) is not re-hashed until `--full` is used.
- Symbolic links are skipped unless `follow_symlinks = true`.
