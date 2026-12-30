import argparse
import sys

from trashify.console import SCRIPT_NAME
from trashify.empty import clear_trash
from trashify.listing import list_trash_content
from trashify.remove import move_to_trash
from trashify.restore import restore_from_trash


def build_parser() -> argparse.ArgumentParser:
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

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    if args.empty:
        if args.files or args.list or args.restore:
            parser.error(
                f"{SCRIPT_NAME}: --empty does not accept files or other modes."
            )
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
