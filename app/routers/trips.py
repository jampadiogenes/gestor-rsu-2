from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Trip, Route, StatusEnum
from app.schemas import Trip, TripCreate
import json
from datetime import datetime

router = APIRouter()

@router.post("/trips/start", response_model=Trip)
def start_trip(trip: TripCreate, db: Session = Depends(get_db)):
    route = db.query(Route).filter(Route.id == trip.route_id).first()
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")
    db_trip = Trip(
        driver_id=trip.driver_id,
        vehicle_id=trip.vehicle_id,
        route_id=trip.route_id,
        route_snapshot=route.polyline,  # snapshot
        buffer_meters=1000.0
    )
    db.add(db_trip)
    db.commit()
    db.refresh(db_trip)
    return db_trip

@router.post("/trips/{trip_id}/finish")
def finish_trip(trip_id: int, db: Session = Depends(get_db)):
    trip = db.query(Trip).filter(Trip.id == trip_id).first()
    if not trip or trip.status == StatusEnum.CLOSED:
        raise HTTPException(status_code=404, detail="Trip not found or already closed")
    trip.status = StatusEnum.CLOSED
    trip.end_time = datetime.utcnow()
    db.commit()
    return {"message": "Trip finished"}

@router.get("/trips", response_model=list[Trip])
def read_trips(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    trips = db.query(Trip).offset(skip).limit(limit).all()
    return trips

@router.get("/trips/{trip_id}", response_model=Trip)
def read_trip(trip_id: int, db: Session = Depends(get_db)):
    trip = db.query(Trip).filter(Trip.id == trip_id).first()
    if trip is None:
        raise HTTPException(status_code=404, detail="Trip not found")
    return trip