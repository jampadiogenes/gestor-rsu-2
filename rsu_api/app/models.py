from sqlalchemy import String, Integer, ForeignKey, DateTime, Float, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from .database import Base

class Driver(Base):
    __tablename__ = "drivers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    license_number: Mapped[str] = mapped_column(String(50), nullable=True)

    trips = relationship("Trip", back_populates="driver")


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    plate: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)  # device_id = plate
    description: Mapped[str] = mapped_column(String(100), nullable=True)

    trips = relationship("Trip", back_populates="vehicle")
    gps_points = relationship("GPSPoint", back_populates="vehicle")


class Trip(Base):
    __tablename__ = "trips"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    driver_id: Mapped[int] = mapped_column(ForeignKey("drivers.id"))
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id"))
    start_time: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    end_time: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    total_weight: Mapped[float] = mapped_column(Float, nullable=True)

    driver = relationship("Driver", back_populates="trips")
    vehicle = relationship("Vehicle", back_populates="trips")
    alerts = relationship("Alert", back_populates="trip")
    events = relationship("TripEvent", back_populates="trip")
    gps_points = relationship("GPSPoint", back_populates="trip")


class TripEvent(Base):
    __tablename__ = "trip_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"), index=True)

    # tipos sugeridos: DESVIO_START, DESVIO_END, STOP_LONG_START, STOP_LONG_END
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)

    # opcional: guardar um JSON como texto (payload do GPS / detalhe do cálculo)
    payload: Mapped[str] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    trip = relationship("Trip", back_populates="events")


class GPSPoint(Base):
    __tablename__ = "gps_points"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id"), index=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"), index=True, nullable=True)

    # device_id = placa (ex: ABC-1234)
    device_id: Mapped[str] = mapped_column(String(50), index=True)

    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)

    speed: Mapped[float] = mapped_column(Float, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    raw_payload: Mapped[str] = mapped_column(Text, nullable=True)

    vehicle = relationship("Vehicle", back_populates="gps_points")
    trip = relationship("Trip", back_populates="gps_points")


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"))
    type: Mapped[str] = mapped_column(String(50))  # DESVIO / PARADA
    severity: Mapped[str] = mapped_column(String(20))  # CRITICAL / WARN
    message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    resolved: Mapped[bool] = mapped_column(default=False)

    trip = relationship("Trip", back_populates="alerts")
