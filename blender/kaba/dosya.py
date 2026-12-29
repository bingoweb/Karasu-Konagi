"""What is kept for later is whole or it is not there: a new file is written beside the old one, brought to the disk, and only then put in its place. A run that
breaks off, or a house whose power fails, leaves the old one as it was."""
import os


def whole(path, write):
    """write: fills a file, given where it is to be."""
    path.parent.mkdir(parents=True, exist_ok=True)
    half = path.with_name(f"{path.stem}_{os.getpid()}{path.suffix}")
    try:
        write(half)
        with half.open("rb+") as f:
            os.fsync(f.fileno())
        half.replace(path)
    finally:
        half.unlink(missing_ok=True)
