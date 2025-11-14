from sqlalchemy import Column, Integer, BigInteger, String, DateTime, Float, ARRAY, Boolean, Enum as SqlEnum, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

Base = declarative_base()


class Language(enum.Enum):
    EN = "en"
    UA = "ua"
    RU = "ru"


class Users(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, unique=True, nullable=False)
    username = Column(String(100))
    language = Column(SqlEnum(Language), default=Language.UA)
    started_at = Column(DateTime, default=datetime.utcnow)
    last_action = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    lead = Column(Boolean, default=False)
    avg_budget = Column(Float, default=0.0)
    reason_decline = Column(String(255))
    response_time = Column(Float, default=0.0)

    messages = relationship("Messages", back_populates="user", cascade="all, delete")
    requested_apartments = relationship("RequestedApartment", back_populates="user", cascade="all, delete")


class Messages(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    message = Column(String(255), nullable=False)
    published_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("Users", back_populates="messages")

    replies = relationship("Replies", back_populates="message", cascade="all, delete")


class Replies(Base):
    __tablename__ = "replies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=False)
    reply = Column(String(2555), nullable=False)
    published_at = Column(DateTime, default=datetime.utcnow)

    message = relationship("Messages", back_populates="replies")


class RequestedApartment(Base):
    __tablename__ = "requested_apartments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    phone = Column(String(255), nullable=True, default=None)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    district_ids = Column(ARRAY(Integer), nullable=False)
    microarea_ids = Column(ARRAY(Integer), nullable=False)
    street_ids = Column(ARRAY(Integer), nullable=False)
    condition_in = Column(ARRAY(Integer), nullable=False)
    rooms_in = Column(ARRAY(Integer), nullable=False)
    price_min = Column(Float, nullable=False)
    price_max = Column(Float, nullable=False)
    area_min = Column(Float, nullable=False)
    area_max = Column(Float, nullable=False)
    floor_min = Column(Integer, nullable=False)
    floor_max = Column(Integer, nullable=False)
    floors_total_max = Column(Integer, nullable=False)
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)
    radius_km = Column(Float, nullable=False)
    appartment_ids = Column(ARRAY(Integer), nullable=False)

    user = relationship("Users", back_populates="requested_apartments")
    
