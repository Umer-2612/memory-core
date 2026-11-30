"""
Conversation model for MemoryCore.
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.context import Context
    from app.models.memory import Memory
    from app.models.user import User


class Conversation(Base):
    """
    Conversation model for managing multi-turn conversations.
    
    Attributes:
        id: Unique identifier (UUID)
        title: Optional title for the conversation
        summary: AI-generated summary of the conversation
        messages: JSON array of message history
        user_id: Foreign key to User
        is_active: Whether the conversation is still active
        created_at: Timestamp of creation
        updated_at: Timestamp of last update
    """

    __tablename__ = "conversations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    title: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )
    summary: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    messages: Mapped[list[dict]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(
        default=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="conversations",
    )
    memories: Mapped[list["Memory"]] = relationship(
        "Memory",
        back_populates="conversation",
        lazy="selectin",
    )
    contexts: Mapped[list["Context"]] = relationship(
        "Context",
        back_populates="conversation",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    @property
    def message_count(self) -> int:
        """Return the number of messages in the conversation."""
        return len(self.messages) if self.messages else 0

    def add_message(self, role: str, content: str) -> None:
        """Add a message to the conversation history."""
        # Assign a new list: in-place appends to a plain JSON column are not
        # tracked by SQLAlchemy, so the change would never be saved.
        self.messages = [
            *(self.messages or []),
            {
                "role": role,
                "content": content,
                "timestamp": datetime.utcnow().isoformat(),
            },
        ]

    def __repr__(self) -> str:
        return f"<Conversation(id={self.id}, title={self.title}, messages={self.message_count})>"
