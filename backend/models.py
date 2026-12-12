from sqlalchemy import (
    String, Integer, BigInteger, Boolean, DateTime,
    ForeignKey, Text, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from database import Base


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(80), default="Salon")
    description: Mapped[str] = mapped_column(Text, default="")
    address: Mapped[str] = mapped_column(String(255), default="")
    phone: Mapped[str] = mapped_column(String(40), default="")
    owner_telegram_id: Mapped[int] = mapped_column(BigInteger, index=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)

    services = relationship(
        "Service",
        back_populates="organization",
        cascade="all, delete-orphan"
    )

    slots = relationship(
        "Slot",
        back_populates="organization",
        cascade="all, delete-orphan"
    )


class Service(Base):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id")
    )
    name: Mapped[str] = mapped_column(String(160))
    duration_minutes: Mapped[int] = mapped_column(
        Integer,
        default=60
    )
    price: Mapped[int] = mapped_column(Integer, default=0)

    active: Mapped[bool] = mapped_column(Boolean, default=True)

    organization = relationship(
        "Organization",
        back_populates="services"
    )


class Slot(Base):
    __tablename__ = "slots"

    id: Mapped[int] = mapped_column(primary_key=True)

    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id"),
        index=True
    )

    service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id")
    )

    starts_at: Mapped[datetime] = mapped_column(
        DateTime,
        index=True
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="available"
    )

    organization = relationship(
        "Organization",
        back_populates="slots"
    )


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True)

    slot_id: Mapped[int] = mapped_column(
        ForeignKey("slots.id"),
        unique=True
    )

    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id"),
        index=True
    )

    service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id")
    )

    customer_telegram_id: Mapped[int] = mapped_column(
        BigInteger,
        index=True
    )

    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    customer_name: Mapped[str] = mapped_column(String(160))

    customer_phone: Mapped[str] = mapped_column(
        String(40),
        default=""
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="confirmed"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )

    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )


class Waitlist(Base):
    __tablename__ = "waitlist"

    id: Mapped[int] = mapped_column(primary_key=True)

    slot_id: Mapped[int] = mapped_column(
        ForeignKey("slots.id"),
        index=True
    )

    customer_telegram_id: Mapped[int] = mapped_column(
        BigInteger,
        index=True
    )

    customer_name: Mapped[str] = mapped_column(String(160))

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="waiting"
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)

    full_name: Mapped[str] = mapped_column(String(160))

    email: Mapped[str] = mapped_column(
        String(190),
        unique=True,
        index=True
    )

    phone: Mapped[str | None] = mapped_column(String(40), default="")

    telegram_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    password_hash: Mapped[str] = mapped_column(String(255))

    role: Mapped[str] = mapped_column(
        String(30),
        default="customer"
    )

    organization_id: Mapped[int | None] = mapped_column(
        ForeignKey("organizations.id"),
        nullable=True
    )

    active: Mapped[bool] = mapped_column(
        Boolean,
        default=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )