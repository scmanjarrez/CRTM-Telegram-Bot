"""JSON API endpoints."""

from starlette.routing import BaseRoute

from crtm_bot.web.api import bus_routes, catalog, favorites, info, stops

routes: list[BaseRoute] = [
    *catalog.routes,
    *stops.routes,
    *bus_routes.routes,
    *favorites.routes,
    *info.routes,
]
"""Routes mounted under /api."""
