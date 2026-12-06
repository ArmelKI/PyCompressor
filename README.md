# PyCompressor

Desktop tool for compressing JPEG and PNG images and optimizing PDF content streams. Choose files, adjust JPEG quality, and optionally resize images wider than 1920 px. The interface stays responsive while the batch runs.

## Run locally

Requires Python 3.10+ and Tk. On Debian or Ubuntu, install the `python3-tk` package if Python cannot import `tkinter`.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

On Windows, use `.venv\Scripts\python.exe` after creating the virtual environment.

Output files are placed alongside their inputs with a `_min` suffix. Existing filenames are kept and subsequent runs use a numbered suffix. Unprocessed entries remain in the file list for inspection or retry. JPEG quality does not change PNG or PDF output. Some already-optimized files can grow, which is reported in the batch summary.

```bash
.venv/bin/python -m unittest discover -s tests
```
