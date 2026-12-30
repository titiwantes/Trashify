import os
import shutil

from trashify.console import confirm, print_error
from trashify.storage import (
    TRASH_PATH,
    delete_original_path,
    get_trash_content,
    is_real_dir,
)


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
            if is_real_dir(path):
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
