"""Shared schema owned by Member 1. Agree changes before editing these tables."""
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class User(Base):
    __tablename__ = 'users'
    __table_args__ = (CheckConstraint("role IN ('user', 'admin')", name='ck_user_role'),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(128))
    role: Mapped[str] = mapped_column(String(10), default='user', server_default='user')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    websites: Mapped[list['Website']] = relationship(back_populates='owner', cascade='all, delete-orphan', passive_deletes=True)


class Website(Base):
    __tablename__ = 'websites'
    __table_args__ = (UniqueConstraint('owner_id', 'url', name='uq_website_owner_url'),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    name: Mapped[str] = mapped_column(String(100))
    url: Mapped[str] = mapped_column(String(2048))
    contact_phone_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    owner: Mapped[User] = relationship(back_populates='websites')
    monitoring_results: Mapped[list['MonitoringResult']] = relationship(back_populates='website', cascade='all, delete-orphan', passive_deletes=True)


class MonitoringResult(Base):
    __tablename__ = 'monitoring_results'
    __table_args__ = (
        CheckConstraint('http_status IS NULL OR (http_status >= 100 AND http_status <= 599)', name='ck_http_status'),
        CheckConstraint('response_time_ms >= 0', name='ck_response_time'),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    website_id: Mapped[int] = mapped_column(ForeignKey('websites.id', ondelete='CASCADE'), index=True)
    checked_url: Mapped[str] = mapped_column(String(2048))
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    available: Mapped[bool] = mapped_column(Boolean)
    resolved_ips: Mapped[list[str]] = mapped_column(JSON)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    http_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    response_time_ms: Mapped[float] = mapped_column(Float)
    error: Mapped[str | None] = mapped_column(String(100), nullable=True)
    website: Mapped[Website] = relationship(back_populates='monitoring_results')
