"""Shared test setup.

User data goes to a temporary folder, never to the repo or to Documents: paths.py reads APEX_DATA / APEX_LOCAL
at import time, so they are set here, before any app module is imported.
"""

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_TMP = Path(tempfile.mkdtemp(prefix="apex-tests-"))
os.environ.setdefault("APEX_DATA", str(_TMP / "data"))
os.environ.setdefault("APEX_LOCAL", str(_TMP / "local"))

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
