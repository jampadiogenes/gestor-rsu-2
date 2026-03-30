import math
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models import Trip, GpsPoint, TripEvent, Alert, EventTypeEnum, SeverityEnum, StatusEnum
from app.schemas import GpsPointCreate

def haversine_distance(lat1, lon1, lat2, lon2):
    # Simplified distance calculation
    R = 6371000  # Earth radius in meters
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c

def is_point_near_route(point_lat, point_lon, route_polyline, buffer_meters):
    # Simplified: assume polyline is list of [lat, lon], find min distance
    import json
    try:
        points = json.loads(route_polyline)
        min_dist = float('inf')
        for p in points:
            dist = haversine_distance(point_lat, point_lon, p[0], p[1])
            if dist < min_dist:
                min_dist = dist
        return min_dist <= buffer_meters
    except:
        return True  # fallback

def detect_route_deviation(db: Session, trip: Trip, point: GpsPoint):
    if not is_point_near_route(point.latitude, point.longitude, trip.route_snapshot, trip.buffer_meters):
        # Check if deviation persists for 60 seconds
        recent_points = db.query(GpsPoint).filter(
            GpsPoint.trip_id == trip.id,
            GpsPoint.timestamp >= point.timestamp - timedelta(seconds=60)
        ).all()
        deviated = all(not is_point_near_route(p.latitude, p.longitude, trip.route_snapshot, trip.buffer_meters) for p in recent_points)
        if deviated:
            # Check if event already open
            open_event = db.query(TripEvent).filter(
                TripEvent.trip_id == trip.id,
                TripEvent.event_type == EventTypeEnum.ROUTE_DEVIATION,
                TripEvent.status == StatusEnum.OPEN
            ).first()
            if not open_event:
                event = TripEvent(
                    trip_id=trip.id,
                    event_type=EventTypeEnum.ROUTE_DEVIATION,
                    severity=SeverityEnum.CRITICAL,
                    status=StatusEnum.OPEN
                )
                db.add(event)
                db.commit()
                alert = Alert(
                    trip_event_id=event.id,
                    title="Desvio de Rota",
                    message=f"Veículo desviou da rota na viagem {trip.id}",
                    severity=SeverityEnum.CRITICAL
                )
                db.add(alert)
                db.commit()
    else:
        # Close if open
        open_event = db.query(TripEvent).filter(
            TripEvent.trip_id == trip.id,
            TripEvent.event_type == EventTypeEnum.ROUTE_DEVIATION,
            TripEvent.status == StatusEnum.OPEN
        ).first()
        if open_event:
            open_event.status = StatusEnum.CLOSED
            open_event.end_time = datetime.utcnow()
            db.commit()

def detect_long_stop(db: Session, trip: Trip, point: GpsPoint):
    if point.speed < 5:  # low speed or stopped
        # Check last 10 minutes
        ten_min_ago = point.timestamp - timedelta(minutes=10)
        recent_points = db.query(GpsPoint).filter(
            GpsPoint.trip_id == trip.id,
            GpsPoint.timestamp >= ten_min_ago
        ).all()
        stopped = all(p.speed < 5 for p in recent_points)
        if stopped and len(recent_points) > 1:  # at least some points
            open_event = db.query(TripEvent).filter(
                TripEvent.trip_id == trip.id,
                TripEvent.event_type == EventTypeEnum.LONG_STOP,
                TripEvent.status == StatusEnum.OPEN
            ).first()
            if not open_event:
                event = TripEvent(
                    trip_id=trip.id,
                    event_type=EventTypeEnum.LONG_STOP,
                    severity=SeverityEnum.WARN,
                    status=StatusEnum.OPEN
                )
                db.add(event)
                db.commit()
                alert = Alert(
                    trip_event_id=event.id,
                    title="Parada Longa",
                    message=f"Veículo parado por mais de 10 minutos na viagem {trip.id}",
                    severity=SeverityEnum.WARN
                )
                db.add(alert)
                db.commit()
    else:
        # Close if open
        open_event = db.query(TripEvent).filter(
            TripEvent.trip_id == trip.id,
            TripEvent.event_type == EventTypeEnum.LONG_STOP,
            TripEvent.status == StatusEnum.OPEN
        ).first()
        if open_event:
            open_event.status = StatusEnum.CLOSED
            open_event.end_time = datetime.utcnow()
            db.commit()

def process_gps_point(db: Session, gps_data: GpsPointCreate):
    trip = db.query(Trip).filter(Trip.id == gps_data.trip_id, Trip.status == StatusEnum.OPEN).first()
    if not trip:
        return {"error": "Trip not found or closed"}

    point = GpsPoint(**gps_data.dict())
    db.add(point)
    db.commit()

    # Update total distance (simplified: add distance from last point)
    last_point = db.query(GpsPoint).filter(GpsPoint.trip_id == trip.id).order_by(GpsPoint.timestamp.desc()).offset(1).first()
    if last_point:
        dist = haversine_distance(last_point.latitude, last_point.longitude, point.latitude, point.longitude)
        trip.total_distance += dist
        db.commit()

    # Detect events
    detect_route_deviation(db, trip, point)
    detect_long_stop(db, trip, point)

    return {"message": "GPS point processed"}