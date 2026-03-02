from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime
import json
from .database import engine, Base, get_db
from . import models

app = FastAPI(title="Gestor RSU 2.0 API", version="0.1.0")

# CORS: permitir chamadas do mapa (file://, \\wsl$, wordpress, etc.)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/")
def root():
    return {"message": "Gestor RSU 2.0 API online"}

# -------- Drivers --------
@app.post("/drivers")
def create_driver(name: str, license_number: str | None = None, db: Session = Depends(get_db)):
    driver = models.Driver(name=name, license_number=license_number)
    db.add(driver)
    db.commit()
    db.refresh(driver)
    return driver

@app.get("/drivers")
def list_drivers(db: Session = Depends(get_db)):
    return db.query(models.Driver).all()

# -------- Vehicles --------
@app.post("/vehicles")
def create_vehicle(plate: str, description: str | None = None, db: Session = Depends(get_db)):
    vehicle = models.Vehicle(plate=plate, description=description)
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)
    return vehicle

@app.get("/vehicles")
def list_vehicles(db: Session = Depends(get_db)):
    return db.query(models.Vehicle).all()

# -------- Trips --------
@app.post("/trips/start")
def start_trip(driver_id: int, vehicle_id: int, db: Session = Depends(get_db)):
    driver = db.query(models.Driver).filter(models.Driver.id == driver_id).first()
    vehicle = db.query(models.Vehicle).filter(models.Vehicle.id == vehicle_id).first()

    if not driver or not vehicle:
        raise HTTPException(status_code=404, detail="Driver or Vehicle not found")

    open_trip_vehicle = db.query(models.Trip).filter(
        models.Trip.vehicle_id == vehicle_id,
        models.Trip.end_time.is_(None)
    ).first()
    if open_trip_vehicle:
        raise HTTPException(status_code=409, detail="Vehicle already has an open trip")

    open_trip_driver = db.query(models.Trip).filter(
        models.Trip.driver_id == driver_id,
        models.Trip.end_time.is_(None)
    ).first()
    if open_trip_driver:
        raise HTTPException(status_code=409, detail="Driver already has an open trip")

    trip = models.Trip(
        driver_id=driver_id,
        vehicle_id=vehicle_id,
        start_time=datetime.utcnow()
    )

    db.add(trip)
    db.commit()
    db.refresh(trip)
    return trip

@app.post("/trips/{trip_id}/finish")
def finish_trip(trip_id: int, total_weight: float, db: Session = Depends(get_db)):
    trip = db.query(models.Trip).filter(models.Trip.id == trip_id).first()

    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")

    if trip.end_time is not None:
        raise HTTPException(status_code=409, detail="Trip already finished")

    trip.end_time = datetime.utcnow()
    trip.total_weight = total_weight

    db.commit()
    db.refresh(trip)
    return trip

@app.get("/trips")
def list_trips(db: Session = Depends(get_db)):
    return db.query(models.Trip).all()

# -------- Trip Events --------
@app.post("/trip-events")
def create_trip_event(trip_id: int, event_type: str, payload: str | None = None, db: Session = Depends(get_db)):
    trip = db.query(models.Trip).filter(models.Trip.id == trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")

    event = models.TripEvent(
        trip_id=trip_id,
        event_type=event_type,
        payload=payload
    )

    db.add(event)
    db.commit()
    db.refresh(event)
    return event

@app.get("/trip-events/{trip_id}")
def list_trip_events(trip_id: int, db: Session = Depends(get_db)):
    return db.query(models.TripEvent).filter(models.TripEvent.trip_id == trip_id).order_by(models.TripEvent.id.asc()).all()

# -------- GPS (OwnTracks) --------
@app.post("/gps/owntracks")
async def receive_gps(request: Request, db: Session = Depends(get_db)):
    data = await request.json()

    device_id = data.get("device_id")  # placa
    lat = data.get("lat")
    lon = data.get("lon")
    speed = data.get("vel")

    if not device_id or lat is None or lon is None:
        raise HTTPException(status_code=400, detail="Invalid GPS payload")

    vehicle = db.query(models.Vehicle).filter(models.Vehicle.plate == device_id).first()
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    open_trip = db.query(models.Trip).filter(
        models.Trip.vehicle_id == vehicle.id,
        models.Trip.end_time.is_(None)
    ).first()

    gps_point = models.GPSPoint(
        vehicle_id=vehicle.id,
        trip_id=open_trip.id if open_trip else None,
        device_id=device_id,
        lat=lat,
        lon=lon,
        speed=speed,
        recorded_at=datetime.utcnow(),
        raw_payload=json.dumps(data)
    )

    db.add(gps_point)
    db.commit()
    db.refresh(gps_point)

    return {"status": "gps saved", "trip_id": gps_point.trip_id}

# -------- Map helpers --------
@app.get("/vehicles/{vehicle_id}/last-location")
def vehicle_last_location(vehicle_id: int, db: Session = Depends(get_db)):
    vehicle = db.query(models.Vehicle).filter(models.Vehicle.id == vehicle_id).first()
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    last = (
        db.query(models.GPSPoint)
        .filter(models.GPSPoint.vehicle_id == vehicle_id)
        .order_by(models.GPSPoint.recorded_at.desc(), models.GPSPoint.id.desc())
        .first()
    )

    if not last:
        return {"vehicle_id": vehicle_id, "has_location": False}

    return {
        "vehicle_id": vehicle_id,
        "plate": vehicle.plate,
        "has_location": True,
        "lat": last.lat,
        "lon": last.lon,
        "speed": last.speed,
        "recorded_at": last.recorded_at,
        "trip_id": last.trip_id,
    }

@app.get("/trips/{trip_id}/gps-points")
def trip_gps_points(trip_id: int, limit: int = 200, db: Session = Depends(get_db)):
    trip = db.query(models.Trip).filter(models.Trip.id == trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")

    pts = (
        db.query(models.GPSPoint)
        .filter(models.GPSPoint.trip_id == trip_id)
        .order_by(models.GPSPoint.recorded_at.asc(), models.GPSPoint.id.asc())
        .limit(max(1, min(limit, 2000)))
        .all()
    )

    return [
        {
            "id": p.id,
            "lat": p.lat,
            "lon": p.lon,
            "speed": p.speed,
            "recorded_at": p.recorded_at,
            "device_id": p.device_id,
        }
        for p in pts
    ]
