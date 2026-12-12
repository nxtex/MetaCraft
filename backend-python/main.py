import os
import tempfile
from typing import Any

from fastapi import FastAPI, HTTPException, Header, Depends
from pydantic import BaseModel

import minio_client as mc
import extractor
import editor
import metacraft_engine

app = FastAPI(title="MetaCraft Metadata Service", version="2.0.0")
INTERNAL_KEY = os.environ["INTERNAL_API_KEY"]


def verify_internal_key(x_internal_key: str = Header(...)):
    if x_internal_key != INTERNAL_KEY:
        raise HTTPException(status_code=403, detail="Forbidden")


class FileRequest(BaseModel):
    object_key: str
    mime_type: str


class EditRequest(FileRequest):
    edits: dict[str, Any]


class CleanRequest(FileRequest):
    destination_key: str


@app.get("/health")
def health():
    return {"status": "ok", "engine": "metacraft-v2"}


@app.post("/extract", dependencies=[Depends(verify_internal_key)])
def extract_metadata(req: FileRequest):
    path = _download_temp(req.object_key)
    try:
        return metacraft_engine.extract(path)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    finally:
        _remove(path)


@app.post("/audit", dependencies=[Depends(verify_internal_key)])
def audit_metadata(req: FileRequest):
    path = _download_temp(req.object_key)
    try:
        return metacraft_engine.audit(path)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    finally:
        _remove(path)


@app.post("/clean", dependencies=[Depends(verify_internal_key)])
def clean_metadata(req: CleanRequest):
    source = _download_temp(req.object_key)
    destination = None
    try:
        with tempfile.NamedTemporaryFile(suffix=_ext(req.destination_key), delete=False) as tmp:
            destination = tmp.name
        result = metacraft_engine.clean_copy(source, destination)
        mc.upload(req.destination_key, destination, req.mime_type)
        result["object_key"] = req.destination_key
        return result
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    finally:
        _remove(source)
        if destination:
            _remove(destination)


@app.post("/edit", dependencies=[Depends(verify_internal_key)])
def edit_metadata(req: EditRequest):
    path = _download_temp(req.object_key)
    try:
        editor.edit(path, req.mime_type, req.edits)
        mc.upload(req.object_key, path, req.mime_type)
        return metacraft_engine.extract(path)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    finally:
        _remove(path)


def _download_temp(key: str) -> str:
    with tempfile.NamedTemporaryFile(suffix=_ext(key), delete=False) as tmp:
        path = tmp.name
    try:
        mc.download(key, path)
        return path
    except Exception:
        _remove(path)
        raise


def _remove(path: str):
    try:
        os.unlink(path)
    except OSError:
        pass


def _ext(key: str) -> str:
    return os.path.splitext(key)[1] or ".bin"
