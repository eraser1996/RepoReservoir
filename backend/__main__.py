"""Allow running the Reservoir CLI via python -m backend."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
