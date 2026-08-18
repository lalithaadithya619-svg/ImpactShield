"""
Asset service: business logic layer between the API routers and
the Asset ORM model.
"""

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session

from models.asset import Asset
from models.schemas import AssetCreate, AssetUpdate


def list_assets(db: Session) -> list[Asset]:
    return db.query(Asset).order_by(Asset.id).all()


def get_asset(db: Session, asset_id: int) -> Optional[Asset]:
    return db.query(Asset).filter(Asset.id == asset_id).first()


def get_asset_by_hostname(db: Session, hostname: str) -> Optional[Asset]:
    return db.query(Asset).filter(Asset.hostname == hostname).first()


def create_asset(db: Session, asset_in: AssetCreate) -> Asset:
    asset = Asset(**asset_in.model_dump())
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset


def update_asset(db: Session, asset: Asset, updates: AssetUpdate) -> Asset:
    for field, value in updates.model_dump(exclude_unset=True).items():
        setattr(asset, field, value)
    asset.last_activity = datetime.now(timezone.utc)
    db.commit()
    db.refresh(asset)
    return asset


def delete_asset(db: Session, asset: Asset) -> None:
    db.delete(asset)
    db.commit()
