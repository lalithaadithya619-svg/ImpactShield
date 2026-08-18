"""
Pydantic schemas: request/response contracts for the API layer.
Kept separate from the SQLAlchemy models (user.py, asset.py, etc.)
so DB shape and wire shape can evolve independently.
"""

from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, ConfigDict

from models.user import UserRole
from models.device import DeviceStatus
from models.asset import AssetType, AssetCriticality, AssetStatus
from models.resource import DataClassification
from models.policy import Decision


# --------------------------------------------------------------------------
# User
# --------------------------------------------------------------------------
class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    full_name: str
    role: UserRole
    department: Optional[str] = None
    is_active: int
    created_at: datetime
    last_login: Optional[datetime] = None


class UserCreate(BaseModel):
    username: str
    full_name: str
    role: UserRole
    department: Optional[str] = None


# --------------------------------------------------------------------------
# Device
# --------------------------------------------------------------------------
class DeviceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    device_name: str
    device_type: str
    owner_id: Optional[int] = None
    os: Optional[str] = None
    status: DeviceStatus
    trust_score: float
    last_seen: datetime
    registered_at: datetime


class DeviceCreate(BaseModel):
    device_name: str
    device_type: str
    owner_id: Optional[int] = None
    os: Optional[str] = None


# --------------------------------------------------------------------------
# Asset
# --------------------------------------------------------------------------
class AssetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    hostname: str
    ip: str
    type: AssetType
    owner: str
    criticality: AssetCriticality
    status: AssetStatus
    trust_score: float
    last_activity: datetime


class AssetCreate(BaseModel):
    hostname: str
    ip: str
    type: AssetType
    owner: str
    criticality: AssetCriticality = AssetCriticality.MEDIUM
    status: AssetStatus = AssetStatus.ONLINE


class AssetUpdate(BaseModel):
    ip: Optional[str] = None
    owner: Optional[str] = None
    criticality: Optional[AssetCriticality] = None
    status: Optional[AssetStatus] = None
    trust_score: Optional[float] = None


# --------------------------------------------------------------------------
# Resource
# --------------------------------------------------------------------------
class ResourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: Optional[str] = None
    classification: DataClassification
    asset_id: Optional[int] = None
    created_at: datetime


class ResourceCreate(BaseModel):
    name: str
    description: Optional[str] = None
    classification: DataClassification = DataClassification.INTERNAL
    asset_id: Optional[int] = None


# --------------------------------------------------------------------------
# Policy
# --------------------------------------------------------------------------
class PolicyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    role: str
    resource_name: str
    action: str
    default_decision: Decision
    min_trust_score: int
    reason: Optional[str] = None
    created_at: datetime


class PolicyCreate(BaseModel):
    role: str
    resource_name: str
    action: str
    default_decision: Decision
    min_trust_score: int = 0
    reason: Optional[str] = None


# --------------------------------------------------------------------------
# Access control
# --------------------------------------------------------------------------
class AccessCheckRequest(BaseModel):
    user: str          # username
    device: str         # device_name
    resource: str       # resource name
    action: str          # e.g. "READ", "WRITE", "ADMIN"
    timestamp: Optional[datetime] = None
    context: Optional[dict[str, Any]] = None


class AccessCheckResponse(BaseModel):
    decision: Decision
    reason: str
    trust_score: float
    user: str
    device: str
    resource: str
    action: str
    timestamp: datetime


# --------------------------------------------------------------------------
# Trust
# --------------------------------------------------------------------------
class TrustScoreResponse(BaseModel):
    user_id: int
    username: str
    trust_score: float
    factors: dict[str, Any]


# --------------------------------------------------------------------------
# Audit
# --------------------------------------------------------------------------
class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    timestamp: datetime
    actor: str
    device: Optional[str] = None
    resource: str
    action: str
    decision: str
    reason: str
    trust_score: float


# --------------------------------------------------------------------------
# Events (Layer 2 integration contract)
# --------------------------------------------------------------------------
class SecurityEventIn(BaseModel):
    event_type: str
    user: str
    device: Optional[str] = None
    resource: str
    action: str
    metadata: Optional[dict[str, Any]] = None
    timestamp: Optional[datetime] = None


class SecurityEventOut(BaseModel):
    id: int
    status: str = "stored"


# --------------------------------------------------------------------------
# Network graph
# --------------------------------------------------------------------------
class NetworkNode(BaseModel):
    id: str
    label: str
    type: str
    criticality: Optional[str] = None


class NetworkEdge(BaseModel):
    source: str
    target: str
    relationship: str = "connects_to"


class NetworkGraph(BaseModel):
    nodes: list[NetworkNode]
    edges: list[NetworkEdge]
