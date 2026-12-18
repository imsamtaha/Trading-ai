"""Research registry. It cannot install an inference model or a champion."""
from contextlib import contextmanager
from datetime import datetime,timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile


@contextmanager
def registry_lock(target):
    # Stable sibling file: never unlink it while another writer may be waiting.
    target.parent.mkdir(parents=True, exist_ok=True)
    lock_path = Path(str(target) + ".lock")
    if os.name == "nt":
        import msvcrt
        import time

        # Initialize the lock byte exactly once, before any process locks it.
        # Never append/write to the lock file after locking begins: on Windows
        # that write can collide with another process's byte-range lock.
        try:
            descriptor = os.open(
                lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600
            )
        except FileExistsError:
            descriptor = None
        if descriptor is not None:
            with os.fdopen(descriptor, "wb") as initializer:
                initializer.write(b"0")
                initializer.flush()
                os.fsync(initializer.fileno())
        else:
            # Another process may have created the file but not yet initialized
            # its byte. Wait briefly for the one-time initialization to finish.
            for _ in range(500):
                try:
                    if lock_path.stat().st_size >= 1:
                        break
                except FileNotFoundError:
                    pass
                time.sleep(0.01)
            else:
                raise TimeoutError(f"Registry lock initialization timed out: {lock_path}")

        with open(lock_path, "r+b") as handle:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        with open(lock_path, "a+b") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def register_challenger(report,path):
    if report.get('stage')!='RESEARCH_ONLY' or report.get('broker_execution_allowed') is not False or report.get('champion_unchanged') is not True:
        raise ValueError('Research-only provenance required')
    config=report.get('config')
    fingerprint=sha256(json.dumps(config,sort_keys=True,allow_nan=False).encode()).hexdigest()
    if report.get('model_id')!=fingerprint: raise ValueError('Model fingerprint mismatch')
    target=Path(path)
    with registry_lock(target):
        data=json.loads(target.read_text()) if target.exists() else {'schema_version':1,'champion':None,'challengers':{}}
        if data.get('schema_version')!=1 or data.get('champion') is not None:
            raise ValueError('This research registry cannot modify a champion')
        entry={'model_id':fingerprint,'config':config,'status':'REJECTED' if report['status']=='REJECTED' else 'AWAITING_INDEPENDENT_REVIEW',
               'registered_at':datetime.now(timezone.utc).isoformat(),'reviews':{'STC-04':'PENDING','STC-09':'PENDING'},
               'inference_installed':False,'live_activation_allowed':False}
        existing=data['challengers'].get(fingerprint)
        if existing and existing['config']!=config: raise ValueError('Immutable version mismatch')
        # Repeated registration is idempotent and never overwrites a review.
        data['challengers'].setdefault(fingerprint,entry)
        target.parent.mkdir(parents=True,exist_ok=True)
        fd,name=tempfile.mkstemp(dir=target.parent,prefix='.edge-registry-')
        try:
            with os.fdopen(fd,'w') as handle: json.dump(data,handle,allow_nan=False,indent=2)
            os.replace(name,target)
        finally:
            if os.path.exists(name):os.unlink(name)
        return data['challengers'][fingerprint]
