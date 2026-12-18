# Точка входа для хостингов-панелей (SillyDev / Pterodactyl), которые запускают один файл.
import asyncio

from bot.__main__ import main

if __name__ == "__main__":
    asyncio.run(main())
