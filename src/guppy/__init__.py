import asyncio


def main() -> None:
    from guppy.app import main as _main
    asyncio.run(_main())
