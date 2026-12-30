# Trashify

A safe replacement for rm that moves deleted files and directories to a temporary trash, allowing recovery before permanent deletion.

## Installation

Requires [uv](https://docs.astral.sh/uv/). From a clone of this repository:

```bash
uv tool install .
```

## Usage

```bash
trashify file.txt        # move a file to the trash
trashify -r directory    # move a directory and its contents
trashify -d directory    # move an empty directory
trashify --list          # list the contents of the trash
trashify --restore 1 3   # restore items, using the IDs from --list
trashify --empty         # permanently delete everything in the trash
```
