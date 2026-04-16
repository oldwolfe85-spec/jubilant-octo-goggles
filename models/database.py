from sqlalchemy import Column, Integer, String, DateTime, Boolean, Float, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import create_all
from datetime import datetime

Base = declarative_base()

class ValidationLog(Base):
    __tablename__ = "validation_logs"
    id = Column(Integer, primary_key=True, index=True)
    booking_code = Column(String)
    status = Column(String)
    details = Column(Text)
    ip_address = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

class Subscription(Base):
    __tablename__ = "subscriptions"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    phone = Column(String, unique=True)
    booking_code = Column(String)
    national_id = Column(String)
    email = Column(String)
    status = Column(String, default="pending") # pending, approved, rejected
    screenshot_path = Column(String)
    is_active = Column(Boolean, default=False)
    notify_count = Column(Integer, default=0)
    last_check = Column(DateTime)
    last_status = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

class NotificationLog(Base):
    __tablename__ = "notification_logs"
    id = Column(Integer, primary_key=True, index=True)
    subscription_id = Column(Integer)
    channel = Column(String)
    message = Column(Text)
    success = Column(Boolean)
    error_msg = Column(Text)
    sent_at = Column(DateTime, default=datetime.utcnow)
