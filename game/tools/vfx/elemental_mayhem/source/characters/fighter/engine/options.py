"""Where the drawn heads lie and what she wears. KIANA_OUTFIT picks another outfit from outfits.py."""
import os, sys, tempfile
from pathlib import Path

ENGINE = Path(__file__).resolve().parent
ART = ENGINE.parent / 'art'
OUTFIT = os.environ.get('KIANA_OUTFIT', 'shrine_simple')
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'): os.environ.setdefault(k, '1')      # one thread per process; several processes share the work
os.environ.setdefault('NUMBA_CACHE_DIR', os.path.join(tempfile.gettempdir(), 'kiana-numba'))
if str(ENGINE) not in sys.path: sys.path.insert(0, str(ENGINE))
