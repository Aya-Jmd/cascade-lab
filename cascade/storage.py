"""Atomic local JSON checkpoints, including under concurrent persona requests."""
import json
from pathlib import Path
import tempfile


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                         prefix='.'+path.name+'-', suffix='.tmp', delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(value, stream, ensure_ascii=False, allow_nan=False, indent=2)
            stream.flush()
            import os
            os.fsync(stream.fileno())
        # Windows readers (including concurrent cache scans) can hold a short-lived
        # handle without delete sharing. Retry the atomic replacement, never fall
        # back to truncating an existing checkpoint.
        import time
        for attempt in range(6):
            try:
                temporary.replace(path)
                break
            except PermissionError:
                if attempt == 5:
                    raise
                time.sleep(.01 * 2**attempt)
    finally:
        if temporary and temporary.exists():
            temporary.unlink()
