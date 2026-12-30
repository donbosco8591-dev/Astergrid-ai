"""DataMind AI: local, single-user, dataset-scoped model storage.
Only fitted objects created by this process are accepted. Never accept model
bytes from an upload. Validate the local signature and versions before loading.
"""
from collections import OrderedDict
from contextlib import closing
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from threading import RLock
from uuid import uuid4
import hashlib
import hmac
import json
import os
import pickle
import re
import secrets
import sqlite3
import stat
import sys
import tempfile
import zlib

import numpy as np
import pandas as pd
import scipy
import sklearn

MODELS = OrderedDict()
LOCK = RLock()
MAX_MODELS = 5
_PROJECT = hashlib.sha256(str(Path(__file__).resolve().parent).encode()).hexdigest()[:24]
_BASE = Path.home() / ('Library/Application Support' if sys.platform=='darwin' else '.local/share')
_HOME = _BASE / 'DataMind AI' / _PROJECT
_RUNTIME = dict(format=1,python=list(sys.version_info[:2]),sklearn=sklearn.__version__,
                numpy=np.__version__,scipy=scipy.__version__,pandas=pd.__version__)
_SQL = """CREATE TABLE IF NOT EXISTS trained(
 model_id TEXT PRIMARY KEY, dataset_id TEXT NOT NULL, created TEXT NOT NULL,
 header TEXT NOT NULL, signature BLOB NOT NULL, payload BLOB NOT NULL)"""

def _private():
    _HOME.mkdir(mode=0o700,parents=True,exist_ok=True)
    s=_HOME.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode & 0o077:
        raise ValueError("Private model folder access is unavailable.")
    db=_HOME/'models.sqlite3'

    flags = os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW
    flags |= getattr(os, "O_NONBLOCK", 0)

    fd = os.open(db, flags, 0o600)

    try:
        info = os.fstat(fd)

        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_nlink != 1
        ):
            raise ValueError("Unsafe model database.")

        if stat.S_IMODE(info.st_mode) != 0o600:
            os.fchmod(fd, 0o600)

        if stat.S_IMODE(os.fstat(fd).st_mode) != 0o600:
            raise ValueError("Database permissions unavailable.")

    finally:
        os.close(fd)

    return db

def _connect():
    db=_private()
    con=sqlite3.connect(str(db), timeout=10)
    try:
        con.execute('PRAGMA trusted_schema=OFF')
        con.execute(_SQL)
        con.execute('CREATE INDEX IF NOT EXISTS saved_by_dataset ON trained(dataset_id,created DESC)')
        con.commit()
        return con
    except Exception:
        con.close()
        raise

def _key(con):
    path=_HOME/'local.key'
    if not path.exists() and not path.is_symlink():
        if con.execute('SELECT 1 FROM trained LIMIT 1').fetchone():
            raise ValueError("Model key missing. Restore the original local model folder.")
        fd,tmp=tempfile.mkstemp(dir=_HOME)
        try:
            with os.fdopen(fd,'wb') as f:
                f.write(secrets.token_bytes(32))
                f.flush()
                os.fsync(f.fileno())
            try:
                os.link(tmp,path)
            except FileExistsError:
                pass
        finally:
            os.unlink(tmp)
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode & 0o077 or info.st_size!=32:
        raise ValueError("Model key is unavailable or has incorrect permissions.")
    return path.read_bytes()

def _tag(key,header,payload):
    mac=hmac.new(key,b'DataMind:model:v1\0',hashlib.sha256)
    mac.update(header.encode('utf-8'))
    mac.update(b'\0')
    mac.update(payload)
    return mac.digest()

def _remember(mid,entry):
    MODELS[mid]=entry
    MODELS.move_to_end(mid)
    while len(MODELS)>MAX_MODELS:
        MODELS.popitem(last=False)

def _guard(fn):
    @wraps(fn)
    def protected(*args,**kwargs):
        with LOCK:
            try:
                return fn(*args,**kwargs)
            except (OSError,sqlite3.Error) as exc:
                raise ValueError("Cannot access saved models. Check disk space and folder permissions.") from exc
    return protected

@_guard
def register_model(dataset_id, model, report):
    if not isinstance(dataset_id,str) or not dataset_id or not isinstance(report,dict):
        raise ValueError("Missing training information.")
    mid=uuid4().hex
    timestamp=datetime.now(timezone.utc).isoformat()
    entry={'dataset_id':dataset_id,'model':model,'report':report,'created_at':timestamp}
    meta=dict(model_id=mid,dataset_id=dataset_id,created_at=timestamp,runtime=_RUNTIME,
              best_model=str(report.get('best_model') or type(model).__name__),
              target=str(report.get('target','')),problem_type=str(report.get('problem_type','')))
    header=json.dumps(meta,sort_keys=True,separators=(',',':'))
    try:
        payload=zlib.compress(pickle.dumps(entry,protocol=5),level=1)
    except Exception as exc:
        raise ValueError("Could not save the trained pipeline. Check that its components support storage.") from exc
    with closing(_connect()) as con:
        tag=_tag(_key(con),header,payload)
        with con:
            con.execute('INSERT INTO trained VALUES (?,?,?,?,?,?)',
                        (mid,dataset_id,timestamp,header,tag,payload))
    _remember(mid,entry)
    return mid

@_guard
def get_registered_model(dataset_id,model_id):
    unavailable="Model unavailable for this dataset. Load a saved model or train again."
    if not isinstance(model_id,str) or not re.fullmatch(r'[0-9a-f]{32}',model_id):
        raise ValueError(unavailable)
    entry=MODELS.get(model_id)
    if entry is not None:
        if entry['dataset_id']!=dataset_id:
            raise ValueError(unavailable)
        MODELS.move_to_end(model_id)
        return entry
    with closing(_connect()) as con:
        row=con.execute('SELECT header,signature,payload FROM trained WHERE dataset_id=? AND model_id=?',
                        (dataset_id,model_id)).fetchone()
        if not row:
            raise ValueError(unavailable)
        key=_key(con)
    header,tag,payload=row
    if not isinstance(header,str) or not isinstance(tag,bytes) or not isinstance(payload,bytes) or not hmac.compare_digest(tag,_tag(key,header,payload)):
        raise ValueError("Saved model failed its integrity check. Retrain it.")
    meta=json.loads(header)
    if meta.get('dataset_id')!=dataset_id or meta.get('model_id')!=model_id:
        raise ValueError(unavailable)
    if meta.get('runtime')!=_RUNTIME:
        raise ValueError("Python or ML package versions changed. Retrain this model.")
    try:
        entry=pickle.loads(zlib.decompress(payload))
    except Exception as exc:
        raise ValueError("This model cannot be restored. Retrain it.") from exc
    if not isinstance(entry,dict) or entry.get('dataset_id')!=dataset_id or not isinstance(entry.get('report'),dict) or 'model' not in entry:
        raise ValueError(unavailable)
    _remember(model_id,entry)
    return entry

@_guard
def list_registered_models(dataset_id):
    with closing(_connect()) as con:
        rows=con.execute('SELECT model_id,created,header,length(payload) FROM trained WHERE dataset_id=? ORDER BY created DESC, rowid DESC',(dataset_id,))
        result=[]
        for mid,date,header,size in rows:
            try:
                data=json.loads(header)
                if not isinstance(data,dict) or data.get('dataset_id')!=dataset_id or data.get('model_id')!=mid:
                    continue
                result.append(dict(model_id=mid,created_at=date,size_bytes=size,
                    best_model=str(data.get('best_model','Model')),target=str(data.get('target','')),
                    problem_type=str(data.get('problem_type','')),compatible=data.get('runtime')==_RUNTIME))
            except (TypeError,ValueError):
                continue
        return result

print("DataMind persistent model registry ready.")
