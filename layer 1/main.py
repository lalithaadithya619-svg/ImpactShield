"""
RansomShield Layer 1: SECURITY + DATA CORE
FastAPI backend entry point.

This layer is self-contained: IDENTITY, ACCESS, ASSETS, DATA,
POLICIES, TRUST, AUDIT, API. No frontend, dashboard, simulator,
or ML/ransomware logic lives here -- see README.md.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database.database import init_db
from models import user, device, asset, resource, policy, access_event, audit_log  # noqa: F401 (registers models on Base)

from api import assets, users, devices, resources, access, policies, audit, trust, network, events

app = FastAPI(
    title="RansomShield - Layer 1: Security + Data Core",
    description=(
        "Zero Trust identity, access control, asset management, data protection, "
        "and audit logging backend. Designed to run independently and be consumed "
        "by a separate Layer 2 (risk/analytics) service via the /api/events contract."
    ),
    version="1.0.0",
)

# Permissive CORS for local development / integration with Layer 2 and a
# future frontend. Tighten allow_origins for production deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(assets.router)
app.include_router(users.router)
app.include_router(devices.router)
app.include_router(resources.router)
app.include_router(access.router)
app.include_router(policies.router)
app.include_router(audit.router)
app.include_router(trust.router)
app.include_router(network.router)
app.include_router(events.router)


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/", tags=["Health"])
def root():
    return {
        "service": "RansomShield Layer 1",
        "status": "operational",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}
