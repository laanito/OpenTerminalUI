"""Atomic bounded CSV import, with immutable batch/row outcomes and safe recovery."""
from __future__ import annotations

import csv
import io
import math
from typing import Annotated, Literal
from uuid import NAMESPACE_URL, uuid5

from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select

from backend.agent_tools.journal_mutations import JournalCreate, JournalMutations, JournalNotFound, normalized
from backend.models.journal_import import JournalImportBatch, JournalImportRow
from backend.services.agent_mutations import AgentMutationStore, MutationError, MutationOutcome, MutationReceipt, MutationOutcomeUnknown, _operation_id
from backend.services.journal_csv import csv_record_payload
from backend.services.journal_writes import JournalEntryCreate, create_entry, _compute_pnl

MAX_IMPORT_ROWS = 20
MAX_CSV_BYTES = 12000
CSVText = Annotated[str, Field(min_length=1, max_length=MAX_CSV_BYTES,
    description="UTF-8 CSV text, max 12,000 bytes and 20 rows; whole MCP request also limited to 16 KiB. Requires row_key, monetary_currency and timezone-bearing dates. Keep exact original input/operation ID for retries.")]
FIELDS = frozenset(JournalEntryCreate.model_fields) | {"row_key"}
REQUIRED = frozenset({"row_key", "symbol", "direction", "entry_date", "entry_price", "quantity", "monetary_currency"})


class ImportIssue(BaseModel):
    row_number: int | None = Field(default=None, ge=2, le=MAX_IMPORT_ROWS + 2)
    code: Literal["csv_size_or_encoding", "invalid_csv", "missing_header", "duplicate_header", "unknown_header",
        "no_rows", "too_many_rows", "invalid_row", "duplicate_row_key", "nonfinite_outcome"]
    fields: list[str] = Field(default_factory=list, max_length=20)


class ImportPreview(BaseModel):
    status: Literal["valid", "invalid"]
    row_count: int
    row_keys: list[str] = Field(default_factory=list, max_length=MAX_IMPORT_ROWS)
    issues: list[ImportIssue] = Field(default_factory=list, max_length=MAX_IMPORT_ROWS + 2)
    max_rows: int = MAX_IMPORT_ROWS
    max_csv_bytes: int = MAX_CSV_BYTES
    atomic: Literal[True] = True
    persisted: Literal[False] = False
    preview_semantics: Literal["validation_only_not_reserved_or_committed"] = "validation_only_not_reserved_or_committed"


class ImportedRow(BaseModel):
    row_key: str = Field(max_length=64)
    resource_id: str = Field(max_length=36)
    record_id: int = Field(ge=1, le=2147483647)
    resource_revision: Literal[1] = 1


class ImportIndexState(BaseModel):
    status: Literal["not_observed"] = "not_observed"
    indexing_requested: Literal[False] = False


class ImportResult(BaseModel):
    status: Literal["committed"] = "committed"
    receipt: MutationReceipt
    row_count: int = Field(ge=1, le=MAX_IMPORT_ROWS)
    rows: list[ImportedRow] = Field(min_length=1, max_length=MAX_IMPORT_ROWS)
    atomic: Literal[True] = True
    row_semantics: Literal["original_committed_rows_not_current_source_state"] = "original_committed_rows_not_current_source_state"
    indexing: ImportIndexState = Field(default_factory=ImportIndexState)


class ImportLookup(BaseModel):
    status: Literal["found", "not_found"]
    result: ImportResult | None = None


class JournalImportInvalid(MutationError):
    code = "journal_import_invalid_csv"
    def __init__(self, preview):
        super().__init__()
        self.preview = preview


def parse_import(text):
    """Validate the entire bounded input before any domain write; never echo values."""
    issues, rows, keys = [], [], set()
    count = 0
    try:
        if not isinstance(text, str) or not text or len(text.encode("utf-8")) > MAX_CSV_BYTES:
            raise ValueError()
    except (ValueError, UnicodeError):
        return [], ImportPreview(status="invalid", row_count=0, issues=[ImportIssue(code="csv_size_or_encoding")])
    if "\x00" in text:
        return [], ImportPreview(status="invalid", row_count=0, issues=[ImportIssue(code="invalid_csv")])
    try:
        reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff"), newline=""), strict=True)
        headers = reader.fieldnames or []
        if not REQUIRED <= set(headers):
            issues.append(ImportIssue(code="missing_header", fields=sorted(REQUIRED - set(headers))))
        if len(headers) != len(set(headers)):
            issues.append(ImportIssue(code="duplicate_header"))
        if set(headers) - FIELDS:
            issues.append(ImportIssue(code="unknown_header"))
        if issues:
            return [], ImportPreview(status="invalid", row_count=0, issues=issues)
        for count, record in enumerate(reader, start=1):
            if count > MAX_IMPORT_ROWS:
                issues.append(ImportIssue(row_number=count + 1, code="too_many_rows"))
                break
            number = count + 1  # Logical CSV record number, header is 1; not a physical multiline location.
            try:
                if None in record or any(value is None for value in record.values()):
                    raise ValueError()
                try:
                    key = _operation_id(record["row_key"])
                except ValueError:
                    issues.append(ImportIssue(row_number=number, code="invalid_row", fields=["row_key"]))
                    continue
                if key in keys:
                    issues.append(ImportIssue(row_number=number, code="duplicate_row_key", fields=["row_key"]))
                    continue
                keys.add(key)
                payload = JournalCreate.model_validate(csv_record_payload(record))
                pnl, pct = _compute_pnl(payload.direction, payload.entry_price, payload.exit_price, payload.quantity, payload.fees)
                if any(value is not None and not math.isfinite(value) for value in (pnl, pct)):
                    issues.append(ImportIssue(row_number=number, code="nonfinite_outcome"))
                    continue
                rows.append({"row_key": key, "entry": normalized(payload)})
            except ValidationError as exc:
                fields = sorted({str(e["loc"][0]) for e in exc.errors() if e["loc"] and e["loc"][0] in FIELDS})
                issues.append(ImportIssue(row_number=number, code="invalid_row", fields=fields))
            except (ValueError, TypeError, OverflowError):
                issues.append(ImportIssue(row_number=number, code="invalid_row"))
    except (csv.Error, UnicodeError):
        issues.append(ImportIssue(code="invalid_csv"))
    if not count and not issues:
        issues.append(ImportIssue(code="no_rows"))
    rows.sort(key=lambda r: r["row_key"])
    return rows, ImportPreview(status="invalid" if issues else "valid", row_count=count,
        row_keys=[r["row_key"] for r in rows] if not issues else [], issues=issues)


class JournalImports:
    def __init__(self, oauth):
        self.store = AgentMutationStore(oauth, tool="journal_import")
        self.sessions = oauth.sessions

    @staticmethod
    def authorize(db, principal, target_id):
        owner = db.scalar(select(JournalImportBatch.user_id).where(JournalImportBatch.id == target_id).with_for_update())
        if owner is not None and owner != principal.owner_id:
            raise JournalNotFound()

    @staticmethod
    def apply(db, principal, target, request):
        db.add(JournalImportBatch(id=target, user_id=principal.owner_id, row_count=len(request["rows"])))
        db.flush()
        for item in request["rows"]:
            resource = str(uuid5(NAMESPACE_URL, f"openterminalui:journal-import-row:{target}:{item['row_key']}"))
            row = create_entry(db, principal.owner_id, JournalCreate.model_validate(item["entry"]), resource_id=resource)
            JournalMutations.check_outcome(row)
            JournalMutations.invalidate(db, principal.owner_id, row.id)
            db.add(JournalImportRow(batch_id=target, row_key=item["row_key"], resource_id=resource,
                record_id=row.id, resource_revision=row.revision))
        return MutationOutcome(result_code="imported", resource_revision=1)

    def preview(self, token, csv_text):
        self.store._preflight(token)
        return parse_import(csv_text)[1]

    def submit(self, token, operation_id, csv_text):
        operation_id = _operation_id(operation_id)
        principal = self.store._preflight(token)
        rows, preview = parse_import(csv_text)
        if preview.status != "valid":
            raise JournalImportInvalid(preview)
        target = str(uuid5(NAMESPACE_URL, f"openterminalui:journal-import:{principal.owner_id}:{operation_id}"))
        receipt = self.store.execute(token, operation_id=operation_id, target_id=target, payload={"rows": rows},
            authorize_target=self.authorize, apply=self.apply)
        return self.result(token, receipt)

    def result(self, token, receipt):
        # A separate, currently-authorized read of immutable outcome metadata.
        # Failure here may follow a successful commit: reconcile, never replace IDs.
        try:
            initial = self.store._preflight(token)
            with self.sessions.begin() as db:
                principal = self.store._locked(db, token, initial)
                batch = db.scalar(select(JournalImportBatch).where(JournalImportBatch.id == receipt.target_id,
                    JournalImportBatch.user_id == principal.owner_id))
                if batch is None or not 1 <= batch.row_count <= MAX_IMPORT_ROWS:
                    raise MutationOutcomeUnknown()
                records = list(db.scalars(select(JournalImportRow).where(JournalImportRow.batch_id == batch.id)
                    .order_by(JournalImportRow.row_key).limit(MAX_IMPORT_ROWS + 1)))
                if len(records) != batch.row_count:
                    raise MutationOutcomeUnknown()
                rows = [ImportedRow(row_key=r.row_key, resource_id=r.resource_id, record_id=r.record_id,
                    resource_revision=r.resource_revision) for r in records]
                self.store._verify(db, token)
                result = ImportResult(receipt=receipt, row_count=batch.row_count, rows=rows)
            return result
        except MutationError:
            raise
        except Exception:
            raise MutationOutcomeUnknown() from None

    def lookup(self, token, operation_id):
        receipt = self.store.lookup(token, operation_id=operation_id, authorize_target=self.authorize)
        if receipt is None:
            return ImportLookup(status="not_found")
        return ImportLookup(status="found", result=self.result(token, receipt))
