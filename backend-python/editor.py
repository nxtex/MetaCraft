"""Controlled metadata writer. Uses ExifTool so supported formats share one writer."""
from typing import Any
import subprocess

EDITABLE_TAGS = {
    "title", "author", "creator", "artist", "subject", "description",
    "comment", "copyright", "keywords", "genre", "album", "date",
    "creationdate", "modifydate", "software", "imagedescription",
    "usercomment", "rating",
}


def edit(path: str, mime: str, edits: dict[str, Any]):
    if not edits:
        return
    args = ["exiftool", "-overwrite_original"]
    for raw_key, value in edits.items():
        key = str(raw_key).replace(".", ":").split(":")[-1].strip().rsplit("]", 1)[-1]
        if key.lower() not in EDITABLE_TAGS:
            raise ValueError(f"Editing tag is not allowed: {key}")
        if isinstance(value, (dict, list)):
            raise ValueError(f"Unsupported value type for tag: {key}")
        args.append(f"-{key}={'' if value is None else str(value)}")
    args.append(path)
    result = subprocess.run(args, capture_output=True, text=True, timeout=120)
    if result.returncode not in (0, 1):
        raise RuntimeError(result.stderr.strip() or "ExifTool could not write metadata")
