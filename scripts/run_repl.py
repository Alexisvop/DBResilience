"""Phase 4 replication controller CLI. Dry-run unless --execute --confirm dbresilience_repl."""

import sys

from dbresilience.replication import main

if __name__ == "__main__":
    sys.exit(main())
