# ====================================================================================================
# HDM AI Engine — Bot Probe Protection
# Blocks common scanner paths (.env, .git, wp-admin, etc.) before they reach routes.
# ====================================================================================================

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from loguru import logger

BOT_PROBES = [
    "/.env",
    "/.git",
    "/.gitignore",
    "/.htaccess",
    "/.ds_store",
    "/.vscode",
    "/.idea",
    "/.aws",
    "/.ssh",
    "/info.php",
    "/phpinfo.php",
    "/wp-admin",
    "/wp-login.php",
    "/wp-content",
    "/wp-includes",
    "/wp-json",
    "/xmlrpc.php",
    "/administrator",
    "/actuator",
    "/telescope",
    "/graphql",
    "/graphiql",
    "/v2/_catalog",
    "/server-status",
    "/server-info",
    "/trace.axd",
    "/elmah.axd",
    "/debug/default",
    "/ecp/current",
    "/@vite",
    "/_profiler",
    "/___proxy_subdomain_whm",
    "/___proxy_subdomain_cpanel",
    "/config.json",
    "/config.yml",
    "/config.yaml",
    "/backup.zip",
    "/backup.sql",
    "/database.sql",
    "/dump.sql",
    "/cgi-bin",
    "/shell.php",
    "/phpmyadmin",
    "/pma",
    "/admin.php",
    "/adminer.php",
    "/manager/html",
    "/solr",
    "/elasticsearch",
    "/_cluster/health",
    "/_cat/indices",
    "/jenkins",
    "/nexus",
    "/management",
    "/swagger-ui.html",
    "/swagger-resources",
    "/openapi.json",
    "/api-docs",
    "/v3/api-docs",
]


def is_bot_probe(path: str) -> bool:
    p = (path or "").lower()
    return any(
        p == probe or p.startswith(probe + "/") or p.startswith(probe + ".")
        for probe in BOT_PROBES
    )


class BotProtectionMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if is_bot_probe(request.url.path):
            logger.debug(f"Bot probe blocked: {request.url.path} from {request.client.host if request.client else 'unknown'}")
            return JSONResponse(
                status_code=404,
                content={
                    "success": False,
                    "error": "Route not found",
                    "code": "NOT_FOUND",
                    "path": request.url.path,
                },
            )
        return await call_next(request)