"""Per-tool discovery and invocation gates over live owner grants."""
from pydantic import BaseModel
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
    "journal_stats": frozenset({"connection:read", "journal:read"}),
    "journal_calendar": frozenset({"connection:read", "journal:read"}),
    "journal_pnl_curve": frozenset({"connection:read", "journal:read"}),
    "journal_gaps": frozenset({"connection:read", "journal:read"}),
    "notes_external_status": frozenset({"connection:read", "notes:write"}),
    "notes_upsert_external": frozenset({"connection:read", "notes:write"}),
    "notes_operation_get": frozenset({"connection:read", "notes:write"}),
    "journal_create": frozenset({"connection:read", "journal:read", "journal:write"}),
    "journal_update": frozenset({"connection:read", "journal:read", "journal:write"}),
    "journal_close": frozenset({"connection:read", "journal:read", "journal:write"}),
    "journal_reopen": frozenset({"connection:read", "journal:read", "journal:write"}),
    "journal_delete": frozenset({"connection:read", "journal:read", "journal:delete"}),
    "journal_operation_get": frozenset({"connection:read", "journal:read"}),
    "journal_import_preview": frozenset({"connection:read", "journal:read", "journal:write"}),
    "journal_import": frozenset({"connection:read", "journal:read", "journal:write"}),
    "journal_import_get": frozenset({"connection:read", "journal:read", "journal:write"}),
}


TOOL_ANY_SCOPES = {"journal_operation_get": frozenset({"journal:write", "journal:delete"})}


def tool_allowed(name, scopes):
    required = TOOL_SCOPES.get(name)
    return required is not None and required <= scopes and (name not in TOOL_ANY_SCOPES or bool(TOOL_ANY_SCOPES[name] & scopes))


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
                if tool_allowed(tool.name, principal.scopes)]

    async def call_tool(self, name, arguments, context=None):
        required = TOOL_SCOPES.get(name)
        principal = await principal_for(self.grant_store, required) if required is not None else None
        if principal is None or not tool_allowed(name, principal.scopes):
            raise ToolError("Tool access denied. Reconnect with the required permissions and owner approval.")
        result = await super().call_tool(name, arguments, context)
        # Recovery is discoverable under either Journal mutation scope, but a
        # returned receipt must retain its ORIGINAL action's authority at delivery.
        delivery_required = required
        if name == "journal_operation_get":
            structured = getattr(result, "structured_content", None)
            if isinstance(structured, BaseModel):
                structured = structured.model_dump(mode="json")
            if not isinstance(structured, dict) or structured.get("status") not in {"found", "not_found"}:
                raise ToolError("Journal recovery result unavailable")
            receipt = structured.get("receipt")
            if (structured["status"] == "found") != isinstance(receipt, dict):
                raise ToolError("Journal recovery result unavailable")
            if receipt is not None:
                original = receipt.get("tool") if isinstance(receipt, dict) else None
                if original not in {"journal_create", "journal_update", "journal_close", "journal_reopen", "journal_delete"}:
                    raise ToolError("Journal recovery result unavailable")
                delivery_required = TOOL_SCOPES[original]
        # Authorization may have changed while work or output conversion ran.
        principal = await principal_for(self.grant_store, delivery_required)
        if principal is None or not tool_allowed(name, principal.scopes):
            if name in {"notes_upsert_external", "journal_create", "journal_update", "journal_close", "journal_reopen", "journal_delete", "journal_import"}:
                recovery = "journal_import_get" if name == "journal_import" else "notes_operation_get" if name == "notes_upsert_external" else "journal_operation_get"
                raise ToolError(f"Connection permission changed; the action may already have committed. After reconnecting, use {recovery} with the SAME operation_id before retrying. Do not create a replacement ID.")
            raise ToolError("Connection permission changed before the result completed. Reconnect before retrying.")
        return result
