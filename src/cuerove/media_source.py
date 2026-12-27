"""Verified local file references and byte uploads without whole-file copies."""
from contextlib import contextmanager
from pathlib import Path
import hashlib,tempfile

MAX_REFERENCE_BYTES=2*1024**3
MAX_REFERENCE_SECONDS=3600


def source_digest(value):
    if isinstance(value,(str,Path)):
        with Path(value).open('rb') as source:return hashlib.file_digest(source,'sha256').hexdigest()
    return hashlib.sha256(value).hexdigest()


@contextmanager
def source_file(value,suffix,directory=None):
    if isinstance(value,(str,Path)):
        path=Path(value)
        if not path.is_file():raise ValueError('The original recording is unavailable.')
        yield path
    else:
        with tempfile.TemporaryDirectory(dir=directory) as folder:
            path=Path(folder)/('source'+suffix);path.write_bytes(value);yield path
