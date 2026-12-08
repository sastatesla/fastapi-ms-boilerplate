from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4

from app.core.exceptions import ValidationError
from app.utils.generators import generate_code


@dataclass(frozen=True, slots=True)
class Item:
    """Core database/domain entity. Immutable to prevent accidental cross-layer mutation."""

    id: str
    sku: str
    name: str
    description: str
    price_cents: int
    internal_notes: str = ""  # DB-only field stripped by data_project.py
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def create(
        cls,
        name: str,
        description: str,
        price_cents: int,
        internal_notes: str = "",
    ) -> "Item":
        """Enforce domain invariants before creating an Item."""
        cleaned_name = name.strip()
        if not cleaned_name:
            raise ValidationError("Item name cannot be empty.")
        if price_cents < 0:
            raise ValidationError("Item price_cents cannot be negative.")

        return cls(
            id=str(uuid4()),
            sku=generate_code("SKU"),
            name=cleaned_name,
            description=description.strip(),
            price_cents=price_cents,
            internal_notes=internal_notes,
        )


@dataclass(frozen=True, slots=True)
class DomainEvent:
    """Base envelope for asynchronous events published to the message broker."""

    event_id: str = field(default_factory=lambda: str(uuid4()))
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def event_type(self) -> str:
        return self.__class__.__name__


@dataclass(frozen=True, slots=True)
class ItemCreatedEvent(DomainEvent):
    """Emitted whenever a new Item is persisted."""

    item_id: str = ""
    sku: str = ""
    name: str = ""
    price_cents: int = 0
