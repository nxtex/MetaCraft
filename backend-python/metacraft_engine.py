"""MetaCraft metadata inspection, privacy cleaning and consistency auditing.

All operations work on temporary copies. Cleaning never overwrites the source object.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

EXIFTOOL = os.getenv("EXIFTOOL_BIN", "exiftool")


def _run(args: list[str], timeout: int = 90) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)


def extract(path: str) -> dict[str, Any]:
    """Return all ExifTool groups, duplicate tags and embedded metadata instances."""
    result = _run([EXIFTOOL, "-json", "-a", "-G1", "-s", "-struct", "-ee",
                   "-api", "LargeFileSupport=1", path])
    if result.returncode not in (0, 1):
        raise RuntimeError(result.stderr.strip() or "ExifTool extraction failed")
    try:
        records = json.loads(result.stdout or "[]")
    except json.JSONDecodeError as exc:
        raise RuntimeError("ExifTool returned invalid JSON") from exc
    return records[0] if records else {}


def _values(metadata: dict[str, Any], suffixes: tuple[str, ...]) -> list[str]:
    found = []
    for key, value in metadata.items():
        if any(key.lower().endswith(s.lower()) for s in suffixes) and value not in (None, ""):
            found.append(str(value))
    return found


def audit(path: str) -> dict[str, Any]:
    """Run transparent heuristic checks; findings are indicators, not proof of tampering."""
    metadata = extract(path)
    findings: list[dict[str, str]] = []
    dates = _values(metadata, ("DateTimeOriginal", "CreateDate", "ModifyDate",
                               "DateCreated", "CreationDate", "ModDate"))
    if len(set(dates)) > 1:
        findings.append({"severity": "review", "code": "DATE_DIVERGENCE",
                         "title": "Dates incohérentes",
                         "detail": "Plusieurs dates intégrées diffèrent : " + " | ".join(dates[:6])})
    gps = [k for k in metadata if "GPS" in k.upper() and metadata[k] not in (None, "")]
    if gps:
        findings.append({"severity": "privacy", "code": "GPS_PRESENT",
                         "title": "Coordonnées ou données GPS présentes",
                         "detail": f"{len(gps)} champ(s) GPS détecté(s)."})
    software = _values(metadata, ("Software", "CreatorTool", "Producer", "Encoder"))
    if software:
        findings.append({"severity": "info", "code": "SOFTWARE_TRACE",
                         "title": "Trace de logiciel",
                         "detail": "Logiciel(s) déclaré(s) : " + ", ".join(software[:5])})
    raw = Path(path).read_bytes()
    if raw.startswith(b"%PDF"):
        eof_count = len(re.findall(rb"%%EOF", raw))
        if eof_count > 1:
            findings.append({"severity": "review", "code": "PDF_MULTIPLE_EOF",
                             "title": "Plusieurs marqueurs de fin PDF",
                             "detail": f"{eof_count} marqueurs %%EOF détectés ; cela peut correspondre à des révisions incrémentales."})
    if not findings:
        findings.append({"severity": "ok", "code": "NO_RULE_MATCH",
                         "title": "Aucune anomalie heuristique détectée",
                         "detail": "Cela ne constitue pas une preuve d'authenticité ni une garantie d'absence de données cachées."})
    return {"engine": "ExifTool + MetaCraft rules", "findings": findings,
            "metadata_fields": len(metadata), "file_size": len(raw),
            "limitations": ["Les métadonnées peuvent être falsifiées.",
                            "Les règles sont heuristiques et ne remplacent pas une expertise forensique.",
                            "Les métadonnées du système de fichiers ne sont pas incluses."]}


def clean_copy(source_path: str, destination_path: str) -> dict[str, Any]:
    """Create a separate metadata-reduced copy, retaining orientation and ICC profile."""
    shutil.copy2(source_path, destination_path)
    result = _run([EXIFTOOL, "-all=", "-tagsFromFile", "@", "-Orientation",
                   "-ICC_Profile", "-overwrite_original", destination_path], timeout=180)
    if result.returncode not in (0, 1):
        try:
            os.unlink(destination_path)
        except OSError:
            pass
        raise RuntimeError(result.stderr.strip() or "Metadata cleaning failed")
    remaining = extract(destination_path)
    return {"metadata": remaining, "remaining_fields": len(remaining),
            "cleaning_policy": "Remove metadata; retain orientation and ICC profile when supported",
            "source_preserved": True}
