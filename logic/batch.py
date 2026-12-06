from dataclasses import dataclass
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from logic.compressor_img import compress_image
from logic.compressor_pdf import compress_pdf
from logic.file_manager import get_unique_output_path


@dataclass(frozen=True)
class BatchResult:
    total: int
    failures: tuple[Path, ...]
    outputs: tuple[Path, ...]
    original_bytes: int
    compressed_bytes: int


def _publish(source, temp):
    while True:
        target = Path(get_unique_output_path(str(source), suffix="_min"))
        try:
            with target.open("xb"):
                pass
        except FileExistsError:
            continue
        try:
            os.replace(temp, target)
        except OSError:
            target.unlink(missing_ok=True)
            raise
        return target


def compress_batch(files, quality, max_width, progress):
    original_bytes = compressed_bytes = 0
    failures = []
    outputs = []
    for index, file in enumerate(files):
        source = Path(file)
        temp = None
        try:
            extension = source.suffix.lower()
            if extension not in {".pdf", ".jpg", ".jpeg", ".png"}:
                raise ValueError("Unsupported file type")
            before = source.stat().st_size
            with NamedTemporaryFile(dir=source.parent, suffix=extension, delete=False) as handle:
                temp = Path(handle.name)
            if extension == ".pdf":
                succeeded = compress_pdf(str(source), str(temp))
            else:
                succeeded = compress_image(str(source), str(temp), quality=quality, max_width=max_width)
            if not succeeded or not (after := temp.stat().st_size):
                raise ValueError("Compression did not produce an output")
            outputs.append(_publish(source, temp))
            original_bytes += before
            compressed_bytes += after
        except (OSError, ValueError):
            failures.append(source)
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)
            progress(index + 1, len(files))
    return BatchResult(len(files), tuple(failures), tuple(outputs), original_bytes, compressed_bytes)
