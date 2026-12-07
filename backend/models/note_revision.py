"""Owner-bound revision clocks survive Note deletion/recreation (ABA protection)."""
from sqlalchemy import BigInteger, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from backend.shared.db import Base


class NoteRevisionORM(Base):
    __tablename__ = "note_revisions"
    note_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    revision: Mapped[int] = mapped_column(BigInteger)
