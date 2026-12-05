# Agent instructions

- Install: `pip install -e .`
- Test: `python -m pytest -q` — must pass before committing.
- Pure standard library only; do not add runtime dependencies.
- Keep checks deterministic and offline; never send repository contents anywhere.
