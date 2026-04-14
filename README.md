# env-snapshot-cli

CLI tool to save and restore environment variable snapshots.

## Why

Sometimes you tweak your env, break stuff, and wish you had a backup. Or you want to quickly switch between dev/prod/local configs without juggling dotfiles. This thing just dumps your `os.environ` into JSON and brings it back when you need it.

## Quick start

```bash
# save current env
python env_snapshot.py save my-setup

# list all snapshots
python env_snapshot.py list

# restore (merge mode - keeps existing vars not in snapshot)
python env_snapshot.py restore my-setup

# restore (replace mode - clears everything first)
python env_snapshot.py restore my-setup --mode replace

# see what changed between two snapshots
python env_snapshot.py diff my-setup old-setup

# show snapshot contents
python env_snapshot.py show my-setup

# delete a snapshot
python env_snapshot.py delete my-setup

# generate shell export commands (useful for sourcing)
python env_snapshot.py export my-setup
```

## Filtering

Only care about specific vars? Use `--filter`:

```bash
python env_snapshot.py save project-vars --filter PATH,PYTHON,PROJECT
```

This only saves vars starting with those prefixes.

## Custom output directory

Snapshots go to `~/.env-snapshots/` by default. Override with `-o` / `--output-dir`:

```bash
python env_snapshot.py save my-setup -o ./my-snapshots
python env_snapshot.py list --output-dir /some/other/place
```

The legacy `--dir` flag also works for backward compatibility.

## Notes

- Restored vars only affect the current Python process and its children. To actually change your shell env, use the `export` subcommand and source it:
  ```bash
  eval "$(python env_snapshot.py export my-setup)"
  ```
- Snapshots are plain JSON, easy to read/edit with any tool.
- No encryption, no secrets handling. Don't commit snapshot files to repos if they contain sensitive data.
