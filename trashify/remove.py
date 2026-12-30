import os
import shutil
import time

from trashify.console import print_error
from trashify.storage import (
    TRASH_PATH,
    contains_trash,
    delete_original_path,
    is_real_dir,
    save_original_path,
)


def find_problem(filepath: str, recursive: bool, dir: bool) -> str | None:
    if not is_real_dir(filepath):
        return None
    if contains_trash(filepath):
        return "it contains the trash"
    if recursive:
        return None
    if not dir:
        return "Is a directory"
    if os.listdir(filepath):
        return "Directory not empty"
    return None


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
                print_error(f"cannot remove '{filepath}': No such file or directory")
                success = False
            continue

        problem = find_problem(filepath, recursive, dir)
        if problem:
            print_error(f"cannot remove '{filepath}': {problem}")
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
