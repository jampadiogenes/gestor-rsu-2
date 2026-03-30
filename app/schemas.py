from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.models import StatusEnum, SeverityEnum, EventTypeEnum

class DriverBase(BaseModel):
    name: str
    license: str

class DriverCreate(DriverBase):
    pass

class Driver(DriverBase):
    id: int

    class Config:
        from_attributes = True

class VehicleBase(BaseModel):
    plate: str
    model: str

class VehicleCreate(VehicleBase):
    pass

class Vehicle(VehicleBase):
    id: int

    class Config:
        from_attributes = True

class RouteBase(BaseModel):
    name: str
    polyline: str

class RouteCreate(RouteBase):
    pass

class Route(RouteBase):
    id: int

    class Config:
        from_attributes = True

class TripBase(BaseModel):
    driver_id: int
    vehicle_id: int
    route_id: int

class TripCreate(TripBase):
    pass

class Trip(TripBase):
    id: int
    start_time: datetime
    end_time: Optional[datetime]
    route_snapshot: str
    buffer_meters: float
    total_distance: float
    status: StatusEnum

    class Config:
        from_attributes = True

class GpsPointBase(BaseModel):
    trip_id: int
    latitude: float
    longitude: float
    speed: float

class GpsPointCreate(GpsPointBase):
    pass

class GpsPoint(GpsPointBase):
    id: int
    timestamp: datetime

    class Config:
        from_attributes = True

class TripEventBase(BaseModel):
    trip_id: int
    event_type: EventTypeEnum
    severity: SeverityEnum

class TripEvent(TripEventBase):
    id: int
    status: StatusEnum
    start_time: datetime
    end_time: Optional[datetime]

    class Config:
        from_attributes = True

class AlertBase(BaseModel):
    trip_event_id: int
    title: str
    message: str
    severity: SeverityEnum

class Alert(AlertBase):
    id: int
    seen: bool
    resolved: bool
    created_at: datetime

    class Config:
        from_attributes = True

class DashboardSummary(BaseModel):
    total_trips: int
    open_trips: int
    closed_trips: int
    total_weight: float  # assuming weight is tracked, but not in models, maybe add later
    total_distance: float
    total_alerts_open: int
    driver_ranking: List[dict]  # list of {"driver_id": int, "name": str, "trips": int}