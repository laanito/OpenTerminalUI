"""Restrict connection traffic, bound bodies and redact OAuth query logging."""
import asyncio
from urllib.parse import urlsplit
from starlette.responses import JSONResponse


class OAuthBoundary:
    def __init__(self, app, settings):
        self.app, self.settings = app, settings

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "")
        guarded = path.startswith(("/oauth/", "/api/oauth/", "/.well-known/oauth-")) or path == "/mcp"
        if scope["type"] != "http" or not guarded:
            return await self.app(scope, receive, send)
        # Mutate original scope too: uvicorn access logging must not print state,
        # codes or any accidentally supplied credential in the query string.
        scope["otui.oauth_query"] = scope.get("query_string", b"")
        if not path.startswith("/api/oauth/"):
            scope["query_string"] = b""
        headers = dict(scope.get("headers", []))
        async def secured(message):
            if message["type"] == "http.response.start":
                extra = [(b"cache-control", b"no-store"), (b"referrer-policy", b"no-referrer"), (b"x-content-type-options", b"nosniff"), (b"x-frame-options", b"DENY")]
                message["headers"] = [(k, v) for k, v in message.get("headers", []) if k.lower() not in {x[0] for x in extra}] + extra
            await send(message)
        if any(sum(k == name for k, _ in scope.get("headers", [])) > 1 for name in (b"host", b"origin", b"authorization")):
            return await JSONResponse({"detail": "Ambiguous connection headers"}, status_code=400)(scope, receive, secured)
        if self.settings is not None:
            expected = urlsplit(self.settings.issuer).netloc.encode()
            if headers.get(b"host") != expected or (b"origin" in headers and headers[b"origin"] != self.settings.issuer.encode()):
                return await JSONResponse({"detail": "Connection origin is not allowed"}, status_code=403)(scope, receive, secured)
        if len(scope["otui.oauth_query"]) > 8192:
            return await JSONResponse({"detail": "Request too large"}, status_code=413)(scope, receive, secured)
        body = bytearray()
        more = True
        try:
            async with asyncio.timeout(10):
                while more:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        return
                    body.extend(message.get("body", b""))
                    if len(body) > 16384:
                        return await JSONResponse({"detail": "Request too large"}, status_code=413)(scope, receive, secured)
                    more = message.get("more_body", False)
        except TimeoutError:
            return await JSONResponse({"detail": "Request body timed out"}, status_code=408)(scope, receive, secured)
        sent = False
        async def replay():
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()
        await self.app(scope, replay, secured)
