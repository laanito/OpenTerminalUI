"""Shared Note writer serialization and persistent revision clocks.

Every application writer locks the owner before reading or editing a Note. The
clock has no Note FK: deleting/recreating a stable external ID must not reset it.
Legacy HTTP clients may omit a revision; they still advance the same clock.
"""
from sqlalchemy import update
from backend.models.user import User
from backend.models.note_revision import NoteRevisionORM
from backend.services.agent_mutations import MutationDenied, RevisionConflict


def lock_owner(db, owner_id):
    if db.execute(update(User).where(User.id == owner_id).values(hashed_password=User.hashed_password)).rowcount != 1:
        raise MutationDenied()
    db.expire_all()


def revision_of(db, owner_id, note_id, *, exists):
    state = db.get(NoteRevisionORM, note_id, populate_existing=True)
    if state is not None:
        if state.user_id != owner_id:
            raise MutationDenied()
        return state.revision
    # Existing pre-migration/startup-created notes begin at revision 1.
    return 1 if exists else 0


def advance_revision(db, owner_id, note_id, *, exists, expected=None):
    revision = revision_of(db, owner_id, note_id, exists=exists)
    if expected is not None and expected != revision:
        raise RevisionConflict()
    if revision >= 9223372036854775807:
        raise RevisionConflict()
    state = db.get(NoteRevisionORM, note_id)
    if state is None:
        db.add(NoteRevisionORM(note_id=note_id, user_id=owner_id, revision=revision + 1))
    else:
        state.revision = revision + 1
    return revision + 1
