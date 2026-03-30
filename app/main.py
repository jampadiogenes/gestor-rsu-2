from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.db import engine, Base
from app.routers import drivers, vehicles, routes, trips, gps, alerts, dashboard

app = FastAPI(title="Gestor RSU 2.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create tables
Base.metadata.create_all(bind=engine)

# Include routers
app.include_router(drivers.router)
app.include_router(vehicles.router)
app.include_router(routes.router)
app.include_router(trips.router)
app.include_router(gps.router)
app.include_router(alerts.router)
app.include_router(dashboard.router)

@app.get("/health")
def health():
    return {"status": "ok"}