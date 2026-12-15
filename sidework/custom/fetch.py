"""Side work helper: save the given venue pages (polite venue-site Ctx) to sidework/custom/fetch_out/ so per-site
settings can be built offline. Same as sidework.wordpress.fetch, different output folder.
Usage: python -m sidework.custom.fetch URL ..."""
import sys
from pathlib import Path

import sidework.wordpress.fetch as F

F.OUT = Path("sidework/custom/fetch_out")

if __name__ == "__main__":
    F.main(sys.argv[1:])
