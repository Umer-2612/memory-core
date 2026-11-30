"""
Context model for MemoryCore.
Stores contextual information for conversations.
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.conversation import Conversation


class Context(Base):
    """
    Context model for storing conversation context windows.
    
    Attributes:
        id: Unique identifier (UUID)
        conversation_id: Foreign key to Conversation
        context_type: Type of context (system, user_info, retrieved_memories, etc.)
        content: The context content
        extra_metadata: Additional metadata as JSON (column "metadata")
        priority: Priority for context ordering
        token_count: Estimated token count for this context
        created_at: Timestamp of creation
        expires_at: Optional expiration timestamp
    """

    __tablename__ = "contexts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    context_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="general",
        index=True,
    )
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    # "metadata" is reserved on declarative models, so the attribute is
    # renamed while the column keeps its original name.
    extra_metadata: Mapped[dict] = mapped_column(
        "metadata",
        JSON,
        nullable=False,
        default=dict,
    )
    priority: Mapped[int] = mapped_column(
        default=0,
        nullable=False,
    )
    token_count: Mapped[int] = mapped_column(
        default=0,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Relationships
    conversation: Mapped["Conversation"] = relationship(
        "Conversation",
        back_populates="contexts",
    )

    @property
    def is_expired(self) -> bool:
        """Check if the context has expired."""
        if self.expires_at is None:
            return False
        return datetime.utcnow() > self.expires_at

    def __repr__(self) -> str:
        content_preview = self.content[:50] + "..." if len(self.content) > 50 else self.content
        return f"<Context(id={self.id}, type={self.context_type}, content='{content_preview}')>"
