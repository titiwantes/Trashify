import os
import shutil

from trashify.console import print_error
from trashify.storage import TRASH_PATH, delete_original_path, get_trash_content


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
