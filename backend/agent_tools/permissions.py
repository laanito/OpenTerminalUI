"""Per-tool discovery and invocation gates over live owner grants."""
from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.mcpserver.exceptions import ToolError
from starlette.concurrency import run_in_threadpool

TOOL_SCOPES = {
    "connection_status": frozenset({"connection:read"}),
    "instrument_resolve": frozenset({"connection:read", "market:read"}),
    "instrument_quote": frozenset({"connection:read", "market:read"}),
    "instrument_history": frozenset({"connection:read", "market:history"}),
    "instrument_technical": frozenset({"connection:read", "market:technical"}),
    "research_search": frozenset({"connection:read", "research:notes"}),
    "journal_list": frozenset({"connection:read", "journal:read"}),
    "journal_get": frozenset({"connection:read", "journal:read"}),
    "notes_external_status": frozenset({"connection:read", "notes:write"}),
    "notes_upsert_external": frozenset({"connection:read", "notes:write"}),
    "notes_operation_get": frozenset({"connection:read", "notes:write"}),
}


async def principal_for(store, scopes):
    token = get_access_token()
    return await run_in_threadpool(store.verify_access, token.token if token else "",
        resource=store.settings.resource, required_scopes=scopes)


class ScopedMCPServer(MCPServer):
    def __init__(self, *args, grant_store, **kwargs):
        self.grant_store = grant_store
        super().__init__(*args, **kwargs)

    async def list_tools(self):
        principal = await principal_for(self.grant_store, TOOL_SCOPES["connection_status"])
        if principal is None:
            return []
        return [tool for tool in await super().list_tools()
                if tool.name in TOOL_SCOPES and TOOL_SCOPES[tool.name] <= principal.scopes]

    async def call_tool(self, name, arguments, context=None):
        required = TOOL_SCOPES.get(name)
        if required is None or await principal_for(self.grant_store, required) is None:
            raise ToolError("Tool access denied. Reconnect with the required permissions and owner approval.")
        result = await super().call_tool(name, arguments, context)
        # Authorization may have changed while a provider call was in flight.
        if await principal_for(self.grant_store, required) is None:
            raise ToolError("Connection permission changed before the result completed. Reconnect before retrying.")
        return result
