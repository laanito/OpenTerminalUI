"""Per-tool discovery and invocation gates over live owner grants."""
from pydantic import BaseModel
from uuid import UUID
from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.mcpserver.exceptions import ToolError
from starlette.concurrency import run_in_threadpool

TOOL_SCOPES = {
    "connection_status": frozenset({"connection:read"}),
    "portfolio_operation_correction_review": frozenset({"portfolio:read", "portfolio:ledger", "portfolio:operations:correct", "connection:read"}),
    "portfolio_operation_void": frozenset({"portfolio:read", "portfolio:ledger", "portfolio:operations:correct", "connection:read"}),
    "portfolio_operation_amend": frozenset({"portfolio:read", "portfolio:ledger", "portfolio:operations:correct", "connection:read", "portfolio:operations:write"}),
    "portfolio_correction_operation_get": frozenset({"portfolio:read", "portfolio:ledger", "portfolio:operations:correct", "connection:read"}),
    "instrument_resolve": frozenset({"connection:read", "market:read"}),
    "instrument_quote": frozenset({"connection:read", "market:read"}),
    "instrument_history": frozenset({"connection:read", "market:history"}),
    "instrument_technical": frozenset({"connection:read", "market:technical"}),
    "research_search": frozenset({"connection:read", "research:notes"}),
    "portfolio_list": frozenset({"connection:read", "portfolio:read"}),
    "portfolio_get": frozenset({"connection:read", "portfolio:read"}),
    "portfolio_primary_get": frozenset({"connection:read", "portfolio:read"}),
    "portfolio_holdings": frozenset({"connection:read", "portfolio:read", "portfolio:holdings"}),
    "portfolio_holding_get": frozenset({"connection:read", "portfolio:read", "portfolio:holdings"}),
    "portfolio_transactions": frozenset({"connection:read", "portfolio:read", "portfolio:ledger"}),
    "portfolio_transaction_get": frozenset({"connection:read", "portfolio:read", "portfolio:ledger"}),
    "portfolio_funded_base_review": frozenset({"connection:read", "portfolio:read", "portfolio:base:funded:write"}),
    "portfolio_funded_base_set": frozenset({"connection:read", "portfolio:read", "portfolio:base:funded:write"}),
    "portfolio_funded_base_operation_get": frozenset({"connection:read", "portfolio:read", "portfolio:base:funded:write"}),
    "portfolio_opening_cash_review": frozenset({"connection:read", "portfolio:read", "portfolio:cash:evidence"}),
    "portfolio_opening_cash_recover": frozenset({"connection:read", "portfolio:read", "portfolio:cash:evidence", "portfolio:cash:evidence:write"}),
    "portfolio_opening_cash_operation_get": frozenset({"connection:read", "portfolio:read", "portfolio:cash:evidence", "portfolio:cash:evidence:write"}),
    "portfolio_opening_evidence_get": frozenset({"connection:read", "portfolio:read", "portfolio:evidence"}),
    "portfolio_opening_evidence_repair": frozenset({"connection:read", "portfolio:read", "portfolio:evidence", "portfolio:evidence:write"}),
    "portfolio_opening_evidence_operation_get": frozenset({"connection:read", "portfolio:read", "portfolio:evidence", "portfolio:evidence:write"}),
    "portfolio_currency_repair_review": frozenset({"connection:read", "portfolio:read", "portfolio:currency:write"}),
    "portfolio_currency_repair": frozenset({"connection:read", "portfolio:read", "portfolio:currency:write"}),
    "portfolio_currency_operation_get": frozenset({"connection:read", "portfolio:read", "portfolio:currency:write"}),
    "portfolio_base_currency_review": frozenset({"connection:read", "portfolio:read", "portfolio:base:write"}),
    "portfolio_base_currency_set": frozenset({"connection:read", "portfolio:read", "portfolio:base:write"}),
    "portfolio_base_currency_operation_get": frozenset({"connection:read", "portfolio:read", "portfolio:base:write"}),
    "portfolio_report": frozenset({"connection:read", "portfolio:read", "portfolio:report"}),
    "portfolio_create": frozenset({"connection:read", "portfolio:read", "portfolio:accounts:write"}),
    "portfolio_update": frozenset({"connection:read", "portfolio:read", "portfolio:accounts:write"}),
    "portfolio_create_funded": frozenset({"connection:read", "portfolio:read", "portfolio:accounts:funded:create"}),
    "portfolio_account_operation_get": frozenset({"connection:read", "portfolio:read"}),
    "portfolio_delete_review": frozenset({"connection:read", "portfolio:read", "portfolio:accounts:delete"}),
    "portfolio_delete": frozenset({"connection:read", "portfolio:read", "portfolio:accounts:delete"}),
    "portfolio_operation_record": frozenset({"connection:read", "portfolio:read", "portfolio:operations:write"}),
    "portfolio_operation_get": frozenset({"connection:read", "portfolio:read", "portfolio:operations:write"}),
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


TOOL_ANY_SCOPES = {"journal_operation_get": frozenset({"journal:write", "journal:delete"}),
    "portfolio_account_operation_get": frozenset({"portfolio:accounts:write", "portfolio:accounts:delete", "portfolio:accounts:funded:create"})}
PORTFOLIO_ARGUMENTS = {
    "portfolio_operation_correction_review": frozenset({"transaction_id", "portfolio_id"}),
    "portfolio_operation_void": frozenset({"transaction_id", "source_fingerprint", "effect_version", "intent", "operation_id", "reason", "portfolio_id"}),
    "portfolio_operation_amend": frozenset({"transaction_id", "source_fingerprint", "effect_version", "intent", "operation_id", "reason", "replacement", "portfolio_id"}),
    "portfolio_correction_operation_get": frozenset({"operation_id"}),

    "portfolio_create_funded": frozenset({"operation_id", "name", "currency", "starting_cash", "description", "benchmark_symbol"}),
    "portfolio_funded_base_review": frozenset({"portfolio_id"}),
    "portfolio_funded_base_set": frozenset({"operation_id", "portfolio_id", "expected_revision", "source_fingerprint", "currency", "reason", "intent"}),
    "portfolio_funded_base_operation_get": frozenset({"operation_id"}),
    "portfolio_opening_cash_recover": frozenset({"operation_id","portfolio_id","expected_revision","source_fingerprint","currency","boundary_date","provenance","reason"}),
    "portfolio_opening_cash_operation_get": frozenset({"operation_id"}),
    "portfolio_opening_cash_review": frozenset({"portfolio_id"}),
    "portfolio_list": frozenset({"limit", "after_id"}),
    "portfolio_get": frozenset({"portfolio_id"}),
    "portfolio_primary_get": frozenset(),
    "portfolio_holdings": frozenset({"portfolio_id", "limit", "after_id"}),
    "portfolio_holding_get": frozenset({"portfolio_id", "holding_id"}),
    "portfolio_opening_evidence_repair": frozenset({"operation_id", "portfolio_id", "transaction_id", "expected_revision", "changes"}),
    "portfolio_opening_evidence_operation_get": frozenset({"operation_id"}),
    "portfolio_opening_evidence_get": frozenset({"portfolio_id", "transaction_id"}),
    "portfolio_currency_repair_review": frozenset({"portfolio_id", "source_kind", "source_id"}),
    "portfolio_currency_repair": frozenset({"operation_id", "portfolio_id", "source_kind", "source_id", "source_fingerprint", "changes", "reason"}),
    "portfolio_currency_operation_get": frozenset({"operation_id"}),
    "portfolio_base_currency_review": frozenset({"portfolio_id"}),
    "portfolio_base_currency_set": frozenset({"operation_id", "portfolio_id", "expected_revision", "currency", "reason"}),
    "portfolio_base_currency_operation_get": frozenset({"operation_id"}),
    "portfolio_report": frozenset({"portfolio_id", "reporting_currency"}),
    "portfolio_create": frozenset({"operation_id", "account"}),
    "portfolio_update": frozenset({"operation_id", "portfolio_id", "expected_revision", "changes"}),
    "portfolio_account_operation_get": frozenset({"operation_id"}),
    "portfolio_delete_review": frozenset({"portfolio_id"}),
    "portfolio_delete": frozenset({"operation_id", "portfolio_id", "review_id"}),
    "portfolio_operation_record": frozenset({"operation_id", "portfolio_id", "operation"}),
    "portfolio_operation_get": frozenset({"operation_id"}),
    "portfolio_transactions": frozenset({"portfolio_id", "limit", "after_id"}),
    "portfolio_transaction_get": frozenset({"portfolio_id", "transaction_id"}),
}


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
        tools = []
        for tool in await super().list_tools():
            if not tool_allowed(tool.name, principal.scopes):
                continue
            if tool.name in PORTFOLIO_ARGUMENTS:
                # The SDK ignores surplus top-level arguments by default. Keep
                # discovery and our explicit dispatch validation consistent.
                tool = tool.model_copy(update={"input_schema": {**tool.input_schema, "additionalProperties": False}})
            tools.append(tool)
        return tools

    async def call_tool(self, name, arguments, context=None):
        required = TOOL_SCOPES.get(name)
        principal = await principal_for(self.grant_store, required) if required is not None else None
        if principal is None or not tool_allowed(name, principal.scopes):
            raise ToolError("Tool access denied. Reconnect with the required permissions and owner approval.")
        if name in PORTFOLIO_ARGUMENTS and arguments is not None and (
            not isinstance(arguments, dict) or set(arguments) - PORTFOLIO_ARGUMENTS[name]
        ):
            raise ToolError("Use only the declared Portfolio tool arguments; account ownership comes from the connection.")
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
        if name == "portfolio_account_operation_get":
            structured = getattr(result, "structured_content", None)
            if isinstance(structured, BaseModel): structured = structured.model_dump(mode="json")
            if not isinstance(structured, dict) or structured.get("status") not in {"found", "not_found"}:
                raise ToolError("Portfolio account recovery result unavailable")
            receipt = structured.get("receipt")
            if (structured["status"] == "found") != isinstance(receipt, dict): raise ToolError("Portfolio account recovery result unavailable")
            if receipt is not None:
                original = receipt.get("tool")
                if original not in {"portfolio_create", "portfolio_create_funded", "portfolio_update", "portfolio_delete"}: raise ToolError("Portfolio account recovery result unavailable")
                delivery_required = TOOL_SCOPES[original]
        # Authorization may have changed while work or output conversion ran.
        principal = await principal_for(self.grant_store, delivery_required)
        if principal is None or not tool_allowed(name, principal.scopes):
            if name in {"portfolio_operation_void", "portfolio_operation_amend", "notes_upsert_external", "journal_create", "journal_update", "journal_close", "journal_reopen", "journal_delete", "journal_import", "portfolio_create", "portfolio_create_funded", "portfolio_update", "portfolio_delete", "portfolio_operation_record", "portfolio_opening_evidence_repair", "portfolio_currency_repair", "portfolio_base_currency_set", "portfolio_opening_cash_recover", "portfolio_funded_base_set"}:
                recovery = "portfolio_correction_operation_get" if name in {"portfolio_operation_void", "portfolio_operation_amend"} else "portfolio_funded_base_operation_get" if name=="portfolio_funded_base_set" else "portfolio_opening_cash_operation_get" if name=="portfolio_opening_cash_recover" else "portfolio_base_currency_operation_get" if name=="portfolio_base_currency_set" else "portfolio_currency_operation_get" if name=="portfolio_currency_repair" else "portfolio_opening_evidence_operation_get" if name=="portfolio_opening_evidence_repair" else "portfolio_operation_get" if name=="portfolio_operation_record" else "portfolio_account_operation_get" if name in {"portfolio_create", "portfolio_create_funded", "portfolio_update", "portfolio_delete"} else "journal_import_get" if name == "journal_import" else "notes_operation_get" if name == "notes_upsert_external" else "journal_operation_get"
                raise ToolError(f"Connection permission changed; the action may already have committed. After reconnecting, use {recovery} with the SAME operation_id before retrying. Do not create a replacement ID.")
            raise ToolError("Connection permission changed before the result completed. Reconnect before retrying.")
        if name in {"portfolio_operation_correction_review", "portfolio_operation_void", "portfolio_operation_amend", "portfolio_correction_operation_get"}:
            structured = getattr(result, "structured_content", None)
            if isinstance(structured, BaseModel): structured = structured.model_dump(mode="json")
            args = arguments or {}
            if not isinstance(structured, dict): raise ToolError("Correction result unavailable; reconcile SAME operation_id.")
            if name == "portfolio_operation_correction_review":
                if any(structured.get(key) != str(UUID(str(args.get(key)))) for key in ("portfolio_id", "transaction_id")):
                    raise ToolError("Correction review target mismatch.")
            elif name != "portfolio_correction_operation_get":
                correction = structured.get("correction") or {}
                if any(correction.get(key) != str(UUID(str(args.get(source)))) for key, source in
                        (("portfolio_id", "portfolio_id"), ("original_transaction_id", "transaction_id"))):
                    raise ToolError("Correction target mismatch; reconcile SAME operation_id.")
            token = get_access_token()
            try:
                allowed = await run_in_threadpool(self.grant_store.verify_correction_delivery,
                    token.token if token else "", tool=name, result=structured, operation_id=args.get("operation_id"))
            except Exception: allowed = False
            if not allowed: raise ToolError("Correction authority or original outcome changed before delivery; a write may already have committed. Reconnect and use portfolio_correction_operation_get with SAME operation_id.")
        elif name in {"portfolio_funded_base_review", "portfolio_funded_base_set", "portfolio_funded_base_operation_get"}:
            structured=getattr(result,"structured_content",None)
            if isinstance(structured,BaseModel):structured=structured.model_dump(mode="json")
            if not isinstance(structured,dict):raise ToolError("Funded-base result unavailable; reconcile SAME operation_id.")
            if name=="portfolio_funded_base_review":
                if structured.get("portfolio_id")!=str(UUID(str((arguments or {}).get("portfolio_id")))):
                    raise ToolError("Funded-base review target mismatch.")
            elif structured.get("status")=="found":
                if (structured.get("receipt") or {}).get("operation_id")!=(arguments or {}).get("operation_id"):
                    raise ToolError("Funded-base operation mismatch; reconcile SAME operation_id.")
                if name=="portfolio_funded_base_set" and (structured.get("change") or {}).get("portfolio_id")!=str(UUID(str((arguments or {}).get("portfolio_id")))):
                    raise ToolError("Funded-base target mismatch; reconcile SAME operation_id.")
            token=get_access_token()
            try:allowed=await run_in_threadpool(self.grant_store.verify_funded_base_delivery,token.token if token else "",tool=name,result=structured)
            except Exception:allowed=False
            if not allowed:raise ToolError("Funded-base source/authority/outcome changed before delivery; a write may already have committed. Reconnect and use portfolio_funded_base_operation_get with SAME operation_id.")
        elif name in {"portfolio_opening_cash_recover","portfolio_opening_cash_operation_get"}:
            structured=getattr(result,"structured_content",None)
            if isinstance(structured,BaseModel):structured=structured.model_dump(mode="json")
            if isinstance(structured,dict) and structured.get("status")=="found":
                receipt=structured.get("receipt")
                if not isinstance(receipt,dict) or receipt.get("operation_id")!=(arguments or {}).get("operation_id"):
                    raise ToolError("Opening-cash receipt does not match the requested operation; reconcile SAME operation_id.")
                if name=="portfolio_opening_cash_recover" and (structured.get("change") or {}).get("portfolio_id")!=str(UUID(str((arguments or {}).get("portfolio_id")))):
                    raise ToolError("Opening-cash outcome target mismatch; reconcile SAME operation_id.")
            token=get_access_token()
            try:allowed=await run_in_threadpool(self.grant_store.verify_cash_recovery_delivery,token.token if token else "",tool=name,result=structured)
            except Exception:allowed=False
            if not allowed:raise ToolError("Opening-cash recovery authority or outcome changed before delivery; it may already have committed. Reconnect and use portfolio_opening_cash_operation_get with SAME operation_id.")
        elif name == "portfolio_opening_cash_review":
            structured=getattr(result,"structured_content",None)
            if isinstance(structured,BaseModel):structured=structured.model_dump(mode="json")
            requested=str(UUID(str((arguments or {}).get("portfolio_id"))))
            if not isinstance(structured,dict) or structured.get("portfolio_id")!=requested:
                raise ToolError("Opening cash review target does not match the request.")
            token=get_access_token()
            try:allowed=await run_in_threadpool(self.grant_store.verify_cash_review_delivery,token.token if token else "",result=structured)
            except Exception:allowed=False
            if not allowed:raise ToolError("Opening cash review changed or authority expired before delivery. Refresh the review; no write occurred.")
        elif name in {"portfolio_base_currency_review", "portfolio_base_currency_set", "portfolio_base_currency_operation_get"}:
            structured=getattr(result,"structured_content",None)
            if isinstance(structured,BaseModel):structured=structured.model_dump(mode="json")
            if not isinstance(structured,dict):raise ToolError("Base-setting result unavailable; reconcile SAME operation_id.")
            token=get_access_token()
            try:allowed=await run_in_threadpool(self.grant_store.verify_base_delivery,token.token if token else "",tool=name,result=structured)
            except Exception:allowed=False
            if not allowed:raise ToolError("Base-setting authority changed; a write may already have committed. Reconnect and use portfolio_base_currency_operation_get with SAME operation_id.")
        elif name in {"portfolio_currency_repair", "portfolio_currency_operation_get", "portfolio_currency_repair_review"}:
            structured=getattr(result,"structured_content",None)
            if isinstance(structured,BaseModel):structured=structured.model_dump(mode="json")
            if not isinstance(structured,dict):raise ToolError("Currency repair result unavailable; reconcile SAME operation_id.")
            token=get_access_token()
            try:allowed=await run_in_threadpool(self.grant_store.verify_currency_delivery,token.token if token else "",tool=name,result=structured)
            except Exception:allowed=False
            if not allowed:raise ToolError("Currency repair authority changed; a write may already have committed. Reconnect and use portfolio_currency_operation_get with SAME operation_id.")
        elif name in {"portfolio_opening_evidence_repair", "portfolio_opening_evidence_operation_get"}:
            structured=getattr(result,"structured_content",None)
            if isinstance(structured,BaseModel):structured=structured.model_dump(mode="json")
            if not isinstance(structured,dict) or structured.get("status") not in {"found","not_found"}:
                raise ToolError("Opening repair outcome unavailable; reconcile SAME operation_id.")
            receipt,repair=structured.get("receipt"),structured.get("repair")
            if structured["status"]=="found":
                if not isinstance(receipt,dict) or not isinstance(repair,dict) or receipt.get("tool")!="portfolio_opening_evidence_repair" or receipt.get("target_id")!=repair.get("transaction_id"):
                    raise ToolError("Opening repair outcome unavailable; reconcile SAME operation_id.")
                token=get_access_token()
                try:allowed=await run_in_threadpool(self.grant_store.verify_evidence_repair_delivery,token.token if token else "",transaction_id=repair.get("transaction_id"),portfolio_id=repair.get("portfolio_id"))
                except Exception:allowed=False
                if not allowed:raise ToolError("Opening repair authority changed; it may already have committed. Reconnect and use portfolio_opening_evidence_operation_get with SAME operation_id.")
            elif name=="portfolio_opening_evidence_repair" or receipt is not None or repair is not None:
                raise ToolError("Opening repair outcome unavailable; reconcile SAME operation_id.")
        elif name in {"portfolio_operation_record", "portfolio_operation_get"}:
            structured=getattr(result,"structured_content",None)
            if isinstance(structured,BaseModel):structured=structured.model_dump(mode="json")
            if not isinstance(structured,dict) or structured.get("status") not in {"found","not_found"}:raise ToolError("Portfolio operation result unavailable; reconcile SAME operation_id.")
            receipt,operation=structured.get("receipt"),structured.get("operation")
            if structured["status"]=="found":
                if not isinstance(receipt,dict) or not isinstance(operation,dict) or receipt.get("tool")!="portfolio_operation_record" or receipt.get("target_id")!=operation.get("transaction_id"):
                    raise ToolError("Portfolio operation result unavailable; reconcile SAME operation_id.")
                token=get_access_token()
                try:allowed=await run_in_threadpool(self.grant_store.verify_operation_delivery,token.token if token else "",transaction_id=operation.get("transaction_id"),portfolio_id=operation.get("portfolio_id"))
                except Exception:allowed=False
                if not allowed:raise ToolError("Portfolio operation authority changed; it may already have committed. Reconnect and use portfolio_operation_get with the SAME operation_id before retrying.")
            elif name=="portfolio_operation_record" or receipt is not None or operation is not None:raise ToolError("Portfolio operation result unavailable; reconcile SAME operation_id.")
        elif name in {"portfolio_create", "portfolio_create_funded", "portfolio_update", "portfolio_delete", "portfolio_account_operation_get"}:
            structured = getattr(result, "structured_content", None)
            if isinstance(structured, BaseModel): structured = structured.model_dump(mode="json")
            if not isinstance(structured, dict): raise ToolError("Portfolio account result unavailable; reconcile the SAME operation_id.")
            receipt = structured.get("receipt")
            lookup = name == "portfolio_account_operation_get"
            if lookup and (structured.get("status") not in {"found", "not_found"} or (structured["status"] == "found") != isinstance(receipt, dict)):
                raise ToolError("Portfolio account recovery result unavailable")
            if receipt is not None:
                original = receipt.get("tool") if isinstance(receipt, dict) else None
                if original not in {"portfolio_create", "portfolio_create_funded", "portfolio_update", "portfolio_delete"} or (not lookup and original != name):
                    raise ToolError("Portfolio account receipt unavailable; reconcile the SAME operation_id.")
                if original == "portfolio_create_funded" and not lookup:
                    from backend.agent_tools.portfolio_mutations import FundedAccountWriteResult
                    try:FundedAccountWriteResult.model_validate(structured)
                    except Exception:raise ToolError("Funded creation result unavailable; reconcile the SAME operation_id.") from None
                token = get_access_token()
                try:
                    if original == "portfolio_create_funded":
                        allowed = await run_in_threadpool(self.grant_store.verify_funded_creation_delivery,
                            token.token if token else "", receipt=receipt, operation_id=(arguments or {}).get("operation_id"))
                    else:
                        allowed = await run_in_threadpool(self.grant_store.verify_account_receipt_delivery,
                            token.token if token else "", target_id=receipt.get("target_id"), tool=original)
                except Exception: allowed = False
                if not allowed:
                    raise ToolError("Portfolio account authority changed before delivery; an action may already have committed. Reconnect and use portfolio_account_operation_get with the SAME operation_id before retrying.")
            elif not lookup:
                raise ToolError("Portfolio account receipt unavailable; reconcile the SAME operation_id.")
        elif name == "portfolio_delete_review":
            structured = getattr(result, "structured_content", None)
            if isinstance(structured, BaseModel): structured = structured.model_dump(mode="json")
            if not isinstance(structured, dict): raise ToolError("Portfolio deletion review unavailable")
            token=get_access_token()
            try:
                allowed=await run_in_threadpool(self.grant_store.verify_delete_review_delivery, token.token if token else "",
                    portfolio_id=structured.get("portfolio_id"),review_id=structured.get("review_id"),status=structured.get("status"))
            except Exception: allowed=False
            if not allowed: raise ToolError("Portfolio deletion review authority changed. Reconnect and review before any deletion.")
        elif name == "portfolio_opening_evidence_get":
            structured = getattr(result, "structured_content", None)
            if isinstance(structured, BaseModel): structured = structured.model_dump(mode="json")
            if not isinstance(structured, dict) or structured.get("portfolio_id") != str(arguments.get("portfolio_id")) or structured.get("transaction_id") != str(arguments.get("transaction_id")):
                raise ToolError("Portfolio opening evidence unavailable")
            evidence = structured.get("evidence")
            if evidence is not None and (evidence.get("portfolio_id") != structured["portfolio_id"] or evidence.get("transaction_id") != structured["transaction_id"]):
                raise ToolError("Portfolio opening evidence unavailable")
            token = get_access_token()
            try:
                allowed = await run_in_threadpool(self.grant_store.verify_opening_evidence_delivery,
                    token.token if token else "", portfolio_id=structured["portfolio_id"], transaction_id=structured["transaction_id"],
                    has_evidence=evidence is not None, account_scope=structured.get("account_scope"), not_found=structured.get("status")=="not_found")
            except Exception: allowed = False
            if not allowed: raise ToolError("Portfolio opening evidence permission changed before delivery. Reconnect and review account access.")
        elif name in PORTFOLIO_ARGUMENTS:
            structured = getattr(result, "structured_content", None)
            if isinstance(structured, BaseModel):
                structured = structured.model_dump(mode="json")
            if not isinstance(structured, dict):
                raise ToolError("Portfolio read result unavailable")
            is_holding = name in {"portfolio_holdings", "portfolio_holding_get"}
            is_ledger = name in {"portfolio_transactions", "portfolio_transaction_get"}
            plural, singular = ("transactions", "transaction") if is_ledger else ("holdings", "holding") if is_holding else ("accounts", "account")
            rows = structured.get(plural, []) if name in {"portfolio_list", "portfolio_holdings", "portfolio_transactions"} else ([structured[singular]] if structured.get(singular) else [])
            if not isinstance(rows, list) or any(not isinstance(row, dict) or not isinstance(row.get("id"), str) for row in rows):
                raise ToolError("Portfolio read result unavailable")
            token = get_access_token()
            try:
                if name == "portfolio_report":
                    allowed = await run_in_threadpool(self.grant_store.verify_report_delivery,
                        token.token if token else "", portfolio_id=structured.get("portfolio_id"),
                        account_scope=structured.get("account_scope"), fingerprint=structured.get("source_membership_fingerprint"),
                        not_found=structured.get("status") == "not_found")
                elif is_ledger:
                    allowed = await run_in_threadpool(self.grant_store.verify_transactions_delivery,
                        token.token if token else "", portfolio_id=structured.get("portfolio_id"),
                        transactions=[(row["id"], row.get("portfolio_id")) for row in rows], account_scope=structured.get("account_scope"),
                        not_found=structured.get("status") == "not_found")
                elif is_holding:
                    allowed = await run_in_threadpool(self.grant_store.verify_holdings_delivery,
                        token.token if token else "", portfolio_id=structured.get("portfolio_id"),
                        holdings=[(row["id"], row.get("portfolio_id")) for row in rows], account_scope=structured.get("account_scope"),
                        not_found=structured.get("status") == "not_found")
                else:
                    allowed = await run_in_threadpool(self.grant_store.verify_portfolio_delivery,
                        token.token if token else "", portfolio_ids=[row["id"] for row in rows], account_scope=structured.get("account_scope"))
            except Exception:
                raise ToolError("Portfolio read authority could not be confirmed before delivery.") from None
            if not allowed:
                raise ToolError("Portfolio permission changed before delivery. Reconnect and review the permitted accounts.")
        return result
