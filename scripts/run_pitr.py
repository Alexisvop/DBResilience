"""Phase 3 PITR controller CLI. Dry-run unless --execute --confirm dbresilience_pitr."""

import sys

from dbresilience.pitr import main

if __name__ == "__main__":
    sys.exit(main())
