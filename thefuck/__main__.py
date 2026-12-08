"""Allows `python -m thefuck`, useful when the `thefuck` script isn't in
`PATH` yet (e.g. `python -m thefuck --setup` right after `pip install`)."""
from .entrypoints.main import main

if __name__ == '__main__':
    main()
