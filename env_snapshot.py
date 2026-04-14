#!/usr/bin/env python3
"""CLI tool to save and restore environment variable snapshots."""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

DEFAULT_SNAPSHOT_DIR = Path.home() / ".env-snapshots"


def ensure_snapshot_dir(directory):
    """Create the snapshot directory if it doesn't exist."""
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def get_snapshot_path(name, directory):
    """Get the full path for a snapshot file."""
    return directory / f"{name}.json"


def save_snapshot(name, directory, filter_prefix=None):
    """Save current environment variables to a snapshot file."""
    env_dir = ensure_snapshot_dir(directory)
    snapshot_file = get_snapshot_path(name, env_dir)

    if snapshot_file.exists():
        overwrite = input(f"Snapshot '{name}' already exists. Overwrite? [y/N]: ")
        if overwrite.lower() != "y":
            print("Aborted.")
            return

    env_vars = dict(os.environ)

    if filter_prefix:
        prefixes = [p.strip() for p in filter_prefix.split(",")]
        env_vars = {k: v for k, v in env_vars.items()
                    if any(k.startswith(p) for p in prefixes)}

    snapshot_data = {
        "name": name,
        "created_at": datetime.now().isoformat(),
        "host": os.uname().nodename,
        "env_vars": env_vars,
        "count": len(env_vars),
    }

    with open(snapshot_file, "w") as f:
        json.dump(snapshot_data, f, indent=2)

    print(f"Snapshot '{name}' saved with {len(env_vars)} variables to {snapshot_file}")


def restore_snapshot(name, directory, mode="replace"):
    """Restore environment variables from a snapshot file."""
    env_dir = ensure_snapshot_dir(directory)
    snapshot_file = get_snapshot_path(name, env_dir)

    if not snapshot_file.exists():
        print(f"Error: Snapshot '{name}' not found at {snapshot_file}", file=sys.stderr)
        sys.exit(1)

    with open(snapshot_file, "r") as f:
        snapshot_data = json.load(f)

    env_vars = snapshot_data.get("env_vars", {})
    count = len(env_vars)

    if mode == "replace":
        os.environ.clear()

    for key, value in env_vars.items():
        os.environ[key] = value

    print(f"Restored {count} variables from snapshot '{name}' (mode: {mode})")
    print(f"Note: Changes apply to this process and child processes only.")

    if mode == "replace":
        print("WARNING: Previous environment variables not in snapshot were cleared.")


def list_snapshots(directory):
    """List all available snapshots."""
    env_dir = ensure_snapshot_dir(directory)
    snapshot_files = sorted(env_dir.glob("*.json"))

    if not snapshot_files:
        print("No snapshots found.")
        return

    print(f"Snapshots in {env_dir}:")
    print("-" * 60)

    for snapshot_file in snapshot_files:
        with open(snapshot_file, "r") as f:
            try:
                data = json.load(f)
                name = data.get("name", snapshot_file.stem)
                created = data.get("created_at", "unknown")
                count = data.get("count", "?")
                host = data.get("host", "unknown")
                print(f"  {name:<20} | {count:>4} vars | {created[:19]} | {host}")
            except json.JSONDecodeError:
                print(f"  {snapshot_file.stem:<20} | CORRUPTED")

    print("-" * 60)
    print(f"Total: {len(snapshot_files)} snapshot(s)")


def diff_snapshots(name1, name2, directory):
    """Show differences between two snapshots."""
    env_dir = ensure_snapshot_dir(directory)
    file1 = get_snapshot_path(name1, env_dir)
    file2 = get_snapshot_path(name2, env_dir)

    if not file1.exists():
        print(f"Error: Snapshot '{name1}' not found.", file=sys.stderr)
        sys.exit(1)
    if not file2.exists():
        print(f"Error: Snapshot '{name2}' not found.", file=sys.stderr)
        sys.exit(1)

    with open(file1, "r") as f:
        data1 = json.load(f)
    with open(file2, "r") as f:
        data2 = json.load(f)

    env1 = data1.get("env_vars", {})
    env2 = data2.get("env_vars", {})

    keys1 = set(env1.keys())
    keys2 = set(env2.keys())

    only_in_1 = keys1 - keys2
    only_in_2 = keys2 - keys1
    common = keys1 & keys2

    changed = {k for k in common if env1[k] != env2[k]}

    print(f"Diff: {name1} -> {name2}")
    print("=" * 60)

    if only_in_2:
        print(f"\n+ Only in '{name2}' ({len(only_in_2)}):")
        for k in sorted(only_in_2):
            print(f"  + {k}={env2[k]}")

    if only_in_1:
        print(f"\n- Only in '{name1}' ({len(only_in_1)}):")
        for k in sorted(only_in_1):
            print(f"  - {k}={env1[k]}")

    if changed:
        print(f"\n~ Changed ({len(changed)}):")
        for k in sorted(changed):
            print(f"  ~ {k}")
            print(f"    '{name1}': {env1[k]}")
            print(f"    '{name2}': {env2[k]}")

    if not only_in_1 and not only_in_2 and not changed:
        print("No differences found.")

    print(f"\nSummary: +{len(only_in_2)} added, -{len(only_in_1)} removed, ~{len(changed)} changed")


def delete_snapshot(name, directory):
    """Delete a snapshot file."""
    env_dir = ensure_snapshot_dir(directory)
    snapshot_file = get_snapshot_path(name, env_dir)

    if not snapshot_file.exists():
        print(f"Error: Snapshot '{name}' not found.", file=sys.stderr)
        sys.exit(1)

    snapshot_file.unlink()
    print(f"Deleted snapshot '{name}'.")


def show_snapshot(name, directory):
    """Display the contents of a snapshot."""
    env_dir = ensure_snapshot_dir(directory)
    snapshot_file = get_snapshot_path(name, env_dir)

    if not snapshot_file.exists():
        print(f"Error: Snapshot '{name}' not found.", file=sys.stderr)
        sys.exit(1)

    with open(snapshot_file, "r") as f:
        data = json.load(f)

    print(f"Snapshot: {data.get('name', name)}")
    print(f"Created:  {data.get('created_at', 'unknown')}")
    print(f"Host:     {data.get('host', 'unknown')}")
    print(f"Count:    {data.get('count', '?')}")
    print("=" * 60)

    for key, value in sorted(data.get("env_vars", {}).items()):
        print(f"{key}={value}")


def generate_export_script(name, directory, shell="bash"):
    """Generate a shell script to export variables from a snapshot."""
    env_dir = ensure_snapshot_dir(directory)
    snapshot_file = get_snapshot_path(name, env_dir)

    if not snapshot_file.exists():
        print(f"Error: Snapshot '{name}' not found.", file=sys.stderr)
        sys.exit(1)

    with open(snapshot_file, "r") as f:
        data = json.load(f)

    for key, value in sorted(data.get("env_vars", {}).items()):
        escaped_value = value.replace("'", "'\\''")
        print(f"export {key}='{escaped_value}'")


def main():
    parser = argparse.ArgumentParser(
        prog="env-snapshot",
        description="Save and restore environment variable snapshots",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        "--dir",
        type=str,
        default=None,
        dest="output_dir",
        help=f"Custom output directory for snapshots (default: {DEFAULT_SNAPSHOT_DIR})",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    def _add_output_dir_arg(subparser):
        """Add output dir argument to a subparser."""
        subparser.add_argument(
            "-o",
            "--output-dir",
            "--dir",
            type=str,
            default=None,
            dest="sub_output_dir",
            help=f"Custom output directory for snapshots (default: {DEFAULT_SNAPSHOT_DIR})",
        )

    save_parser = subparsers.add_parser("save", help="Save current environment as a snapshot")
    _add_output_dir_arg(save_parser)
    save_parser.add_argument("name", help="Snapshot name")
    save_parser.add_argument(
        "--filter",
        dest="filter_prefix",
        help="Comma-separated list of prefixes to filter (e.g., PATH,HOME)",
    )

    list_parser = subparsers.add_parser("list", help="List all saved snapshots")
    _add_output_dir_arg(list_parser)

    restore_parser = subparsers.add_parser("restore", help="Restore environment from snapshot")
    _add_output_dir_arg(restore_parser)
    restore_parser.add_argument("name", help="Snapshot name")
    restore_parser.add_argument(
        "--mode",
        choices=["replace", "merge"],
        default="merge",
        help="Restore mode: replace clears existing vars first, merge keeps them (default: merge)",
    )

    delete_parser = subparsers.add_parser("delete", help="Delete a snapshot")
    _add_output_dir_arg(delete_parser)
    delete_parser.add_argument("name", help="Snapshot name")

    show_parser = subparsers.add_parser("show", help="Show snapshot contents")
    _add_output_dir_arg(show_parser)
    show_parser.add_argument("name", help="Snapshot name")

    diff_parser = subparsers.add_parser("diff", help="Compare two snapshots")
    _add_output_dir_arg(diff_parser)
    diff_parser.add_argument("name1", help="First snapshot name")
    diff_parser.add_argument("name2", help="Second snapshot name")

    export_parser = subparsers.add_parser("export", help="Generate export commands from snapshot")
    _add_output_dir_arg(export_parser)
    export_parser.add_argument("name", help="Snapshot name")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    directory = Path(args.sub_output_dir or args.output_dir or DEFAULT_SNAPSHOT_DIR)

    if args.command == "save":
        save_snapshot(args.name, directory, args.filter_prefix)
    elif args.command == "restore":
        restore_snapshot(args.name, directory, args.mode)
    elif args.command == "list":
        list_snapshots(directory)
    elif args.command == "delete":
        delete_snapshot(args.name, directory)
    elif args.command == "show":
        show_snapshot(args.name, directory)
    elif args.command == "diff":
        diff_snapshots(args.name1, args.name2, directory)
    elif args.command == "export":
        generate_export_script(args.name, directory)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
