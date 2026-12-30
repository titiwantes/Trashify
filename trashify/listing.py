import datetime

import prettytable

from trashify.storage import get_trash_content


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
