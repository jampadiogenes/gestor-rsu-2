from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, ForeignKey, Enum
from sqlalchemy.orm import relationship
from app.db import Base
import enum
from datetime import datetime

class StatusEnum(str, enum.Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"

class SeverityEnum(str, enum.Enum):
    WARN = "WARN"
    CRITICAL = "CRITICAL"

class EventTypeEnum(str, enum.Enum):
    ROUTE_DEVIATION = "ROUTE_DEVIATION"
    LONG_STOP = "LONG_STOP"

class Driver(Base):
    __tablename__ = "drivers"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    license = Column(String)

class Vehicle(Base):
    __tablename__ = "vehicles"
    id = Column(Integer, primary_key=True, index=True)
    plate = Column(String, unique=True, index=True)
    model = Column(String)

class Route(Base):
    __tablename__ = "routes"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    polyline = Column(Text)  # JSON string or polyline

class Trip(Base):
    __tablename__ = "trips"
    id = Column(Integer, primary_key=True, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"))
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"))
    route_id = Column(Integer, ForeignKey("routes.id"))
    start_time = Column(DateTime, default=datetime.utcnow)
    end_time = Column(DateTime, nullable=True)
    route_snapshot = Column(Text)  # JSON
    buffer_meters = Column(Float, default=1000.0)
    total_distance = Column(Float, default=0.0)
    status = Column(Enum(StatusEnum), default=StatusEnum.OPEN)

    driver = relationship("Driver")
    vehicle = relationship("Vehicle")
    route = relationship("Route")

class GpsPoint(Base):
    __tablename__ = "gps_points"
    id = Column(Integer, primary_key=True, index=True)
    trip_id = Column(Integer, ForeignKey("trips.id"))
    latitude = Column(Float)
    longitude = Column(Float)
    speed = Column(Float)
    timestamp = Column(DateTime, default=datetime.utcnow)

    trip = relationship("Trip")

class TripEvent(Base):
    __tablename__ = "trip_events"
    id = Column(Integer, primary_key=True, index=True)
    trip_id = Column(Integer, ForeignKey("trips.id"))
    event_type = Column(Enum(EventTypeEnum))
    severity = Column(Enum(SeverityEnum))
    status = Column(Enum(StatusEnum), default=StatusEnum.OPEN)
    start_time = Column(DateTime, default=datetime.utcnow)
    end_time = Column(DateTime, nullable=True)

    trip = relationship("Trip")

class Alert(Base):
    __tablename__ = "alerts"
    id = Column(Integer, primary_key=True, index=True)
    trip_event_id = Column(Integer, ForeignKey("trip_events.id"))
    title = Column(String)
    message = Column(Text)
    severity = Column(Enum(SeverityEnum))
    seen = Column(Boolean, default=False)
    resolved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    trip_event = relationship("TripEvent")