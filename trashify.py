import os
import argparse
import json
import shutil
import sys
import datetime
import pwd
import time
import prettytable


TRASH_PATH = ".trash"
INFO_PATH = os.path.join(TRASH_PATH, ".info")
SCRIPT_NAME = "Trashify"


def print_error(message: str):
    print(f"{SCRIPT_NAME}: {message}", file=sys.stderr)


def contains_trash(filepath: str) -> bool:
    target = os.path.realpath(filepath)
    return os.path.commonpath([target, os.path.realpath(TRASH_PATH)]) == target


def save_original_path(entry: str, src: str):
    parent = os.path.realpath(os.path.dirname(src) or os.curdir)
    os.makedirs(INFO_PATH, exist_ok=True)
    with open(os.path.join(INFO_PATH, entry), "w") as info_file:
        json.dump({"path": os.path.join(parent, os.path.basename(src))}, info_file)


def load_original_path(entry: str) -> str | None:
    try:
        with open(os.path.join(INFO_PATH, entry)) as info_file:
            return json.load(info_file)["path"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def delete_original_path(entry: str):
    try:
        os.remove(os.path.join(INFO_PATH, entry))
    except OSError:
        pass


def move_to_trash(
    files: list[str],
    verbose: bool = False,
    recursive: bool = False,
    dir: bool = False,
    force: bool = False,
) -> bool:
    success = True
    os.makedirs(TRASH_PATH, exist_ok=True)

    for filepath in files:
        if not os.path.lexists(filepath):
            if not force:
                print_error(
                    f"cannot remove '{filepath}': No such file or directory"
                )
                success = False
            continue

        if os.path.isdir(filepath) and not os.path.islink(filepath):
            if contains_trash(filepath):
                print_error(f"cannot remove '{filepath}': it contains the trash")
                success = False
                continue
            if not recursive:
                if not dir:
                    print_error(f"cannot remove '{filepath}': Is a directory")
                    success = False
                    continue
                if os.listdir(filepath):
                    print_error(f"cannot remove '{filepath}': Directory not empty")
                    success = False
                    continue

        src = filepath.rstrip(os.sep)
        entry = f"{time.time()}-{os.path.basename(src)}"
        try:
            save_original_path(entry, src)
            shutil.move(src, os.path.join(TRASH_PATH, entry))
        except OSError as error:
            if not os.path.lexists(os.path.join(TRASH_PATH, entry)):
                delete_original_path(entry)
            print_error(f"cannot remove '{filepath}': {error.strerror or error}")
            success = False
            continue
        if verbose:
            print(f"removed '{filepath}'")

    return success


def get_trash_content():
    if not os.path.isdir(TRASH_PATH):
        return {}

    trash_listdir = sorted(os.listdir(TRASH_PATH))

    trash_content = {}

    for content in trash_listdir:
        if content == os.path.basename(INFO_PATH):
            continue
        filepath = os.path.join(TRASH_PATH, content)
        stats = os.lstat(filepath)
        is_dir = os.path.isdir(filepath) and not os.path.islink(filepath)

        trash_content[content] = {
            "id": None,
            "path": load_original_path(content),
            "type": "Dir" if is_dir else "File",
            "owner": pwd.getpwuid(stats.st_uid).pw_name,
            "size": stats.st_size,
            "st_mtime": time.strftime(
                "%Y-%m-%d %H:%M:%S", time.localtime(stats.st_mtime)
            ),
        }
    for idx, (_, value) in enumerate(trash_content.items(), start=1):
        value["id"] = idx

    return trash_content


def list_trash_content():
    trash_content = get_trash_content()

    if not trash_content:
        print("Trash is empty")
        return

    table = prettytable.PrettyTable()

    table.field_names = [
        "ID",
        "Date Moved",
        "Type",
        "Name",
        "Size (bytes)",
        "Owner",
        "Last Modified",
        "Original Path",
    ]

    for name, data in trash_content.items():
        try:
            copy_date, filename = name.split("-", 1)
            copy_date = float(copy_date)
            str_date_moved = datetime.datetime.fromtimestamp(copy_date).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        except ValueError:
            str_date_moved = "Unknown"
            filename = name

        table.add_row(
            [
                data["id"],
                str_date_moved,
                data["type"],
                filename,
                data["size"],
                data["owner"],
                data["st_mtime"],
                data["path"] or "Unknown",
            ]
        )

    print(table)


def restore_from_trash(ids: list[int], verbose: bool = False) -> bool:
    success = True
    entries = {data["id"]: (name, data) for name, data in get_trash_content().items()}

    for entry_id in dict.fromkeys(ids):
        if entry_id not in entries:
            print_error(f"cannot restore '{entry_id}': No such ID in the trash")
            success = False
            continue

        entry, data = entries[entry_id]
        dst = data["path"] or os.path.abspath(entry.split("-", 1)[-1])
        if os.path.lexists(dst):
            print_error(f"cannot restore '{dst}': File exists")
            success = False
            continue

        try:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.move(os.path.join(TRASH_PATH, entry), dst)
        except OSError as error:
            print_error(f"cannot restore '{dst}': {error.strerror or error}")
            success = False
            continue
        delete_original_path(entry)
        if verbose:
            print(f"restored '{dst}'")

    return success


def confirm(question: str) -> bool:
    try:
        return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        print()
        return False


def clear_trash(force: bool = False, verbose: bool = False) -> bool:
    entries = list(get_trash_content())
    if not entries:
        print("Trash is empty")
        return True

    if not force and not confirm(f"Permanently delete {len(entries)} item(s)?"):
        print("Nothing deleted")
        return False

    success = True
    for entry in entries:
        path = os.path.join(TRASH_PATH, entry)
        try:
            if os.path.isdir(path) and not os.path.islink(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
        except OSError as error:
            print_error(f"cannot delete '{path}': {error.strerror or error}")
            success = False
            continue
        delete_original_path(entry)
        if verbose:
            print(f"deleted '{path}'")

    return success


def main():
    parser = argparse.ArgumentParser(
        prog=SCRIPT_NAME,
        description=f"{SCRIPT_NAME} - A safe replacement for rm.",
    )

    parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help=f"{SCRIPT_NAME} directories and their contents recursively.",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Explain what is being done."
    )
    parser.add_argument(
        "-f",
        "--force",
        action="store_true",
        help="Ignore nonexistent files, never prompt (including with --empty).",
    )

    parser.add_argument(
        "-d", "--dir", action="store_true", help="remove empty directories"
    )

    parser.add_argument(
        "-l",
        "--list",
        action="store_true",
        help="List the contents of the trash directory.",
    )

    parser.add_argument(
        "--restore",
        nargs="+",
        type=int,
        metavar="ID",
        help="Restore items to their original location, using the IDs from --list.",
    )

    parser.add_argument(
        "--empty",
        action="store_true",
        help="Permanently delete everything in the trash, after confirmation.",
    )

    parser.add_argument(
        "files",
        nargs="*",
        help="Files or directories to remove. Not used with --list, --restore or --empty.",
    )

    args = parser.parse_args()

    if args.empty:
        if args.files or args.list or args.restore:
            parser.error(f"{SCRIPT_NAME}: --empty does not accept files or other modes.")
        success = clear_trash(force=args.force, verbose=args.verbose)
        sys.exit(0 if success else 1)

    elif args.restore:
        if args.files or args.list:
            parser.error(f"{SCRIPT_NAME}: --restore only accepts IDs.")
        success = restore_from_trash(args.restore, verbose=args.verbose)
        sys.exit(0 if success else 1)

    elif args.list:
        if args.files:
            parser.error(f"{SCRIPT_NAME}: --list does not accept files.")
        list_trash_content()

    else:
        if not args.files:
            parser.error(f"{SCRIPT_NAME}: the following arguments are required: files")
        success = move_to_trash(
            files=args.files,
            verbose=args.verbose,
            recursive=args.recursive,
            dir=args.dir,
            force=args.force,
        )
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
