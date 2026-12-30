import json
import os
import pwd
import time

TRASH_PATH = ".trash"
INFO_PATH = os.path.join(TRASH_PATH, ".info")


def is_real_dir(path: str) -> bool:
    return os.path.isdir(path) and not os.path.islink(path)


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
        is_dir = is_real_dir(filepath)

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
