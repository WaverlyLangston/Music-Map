"""Platform adapters added per platform (one module each, `collect(ctx, cfg) -> list[raw item]`, `VERSION = n`).
A config's `adapter: <name>` resolves to adapters.ADAPTERS[name] or, failing that, to musicmap/venuesite/plat/<name>.py.
"""
