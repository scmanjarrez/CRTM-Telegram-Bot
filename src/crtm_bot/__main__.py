import anyio

from crtm_bot.api import cache

if __name__ == "__main__":
    api_cache = anyio.run(cache.load_cache)
