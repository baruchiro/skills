"""Create a synthetic 'download folder' for manual runs: python tests/make_synthetic.py DIR"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_photocull import make_download  # noqa: E402

dest = Path(sys.argv[1])
if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
    sys.exit(f"refusing to write into an existing file or non-empty directory: {dest}")
make_download(dest)
