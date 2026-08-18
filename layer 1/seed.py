"""
Seed script: populates the database with the demo data specified
in the spec (assets, users, devices, resources) plus a starter
least-privilege policy table covering the spec's worked examples.

Idempotent: safe to run multiple times, skips rows that already
exist by their unique key.

Usage:
    python -m database.seed
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.database import SessionLocal, init_db
from models.user import User, UserRole
from models.device import Device, DeviceStatus
from models.asset import Asset, AssetType, AssetCriticality, AssetStatus
from models.resource import Resource, DataClassification
from models.policy import Policy, Decision


def seed_assets(db):
    assets = [
        ("fw-edge-01", "10.0.0.1", AssetType.FIREWALL, "IT Ops", AssetCriticality.CRITICAL),
        ("web-01", "10.0.1.10", AssetType.WEB_SERVER, "IT Ops", AssetCriticality.HIGH),
        ("app-01", "10.0.2.10", AssetType.APPLICATION_SERVER, "Engineering", AssetCriticality.HIGH),
        ("db-01", "10.0.3.10", AssetType.DATABASE_SERVER, "Engineering", AssetCriticality.CRITICAL),
        ("file-01", "10.0.4.10", AssetType.FILE_SERVER, "IT Ops", AssetCriticality.MEDIUM),
        ("backup-01", "10.0.5.10", AssetType.BACKUP_SERVER, "IT Ops", AssetCriticality.CRITICAL),
        ("dev-pc-01", "10.0.10.11", AssetType.WORKSTATION, "Engineering", AssetCriticality.MEDIUM),
        ("emp-pc-01", "10.0.10.21", AssetType.WORKSTATION, "Operations", AssetCriticality.LOW),
        ("admin-pc-01", "10.0.10.31", AssetType.WORKSTATION, "IT Ops", AssetCriticality.HIGH),
        ("dc-01", "10.0.0.10", AssetType.DOMAIN_CONTROLLER, "IT Ops", AssetCriticality.CRITICAL),
    ]
    for hostname, ip, atype, owner, crit in assets:
        exists = db.query(Asset).filter(Asset.hostname == hostname).first()
        if exists:
            continue
        db.add(Asset(
            hostname=hostname, ip=ip, type=atype, owner=owner,
            criticality=crit, status=AssetStatus.ONLINE, trust_score=70.0,
        ))
    db.commit()


def seed_users(db):
    users = [
        ("admin", "Ada Minova", UserRole.ADMIN, "IT Ops"),
        ("analyst", "Sam Rios", UserRole.SECURITY_ANALYST, "Security"),
        ("developer", "Devon Park", UserRole.DEVELOPER, "Engineering"),
        ("employee", "Erin Cole", UserRole.EMPLOYEE, "Operations"),
    ]
    for username, full_name, role, dept in users:
        exists = db.query(User).filter(User.username == username).first()
        if exists:
            continue
        db.add(User(username=username, full_name=full_name, role=role, department=dept, is_active=1))
    db.commit()


def seed_devices(db):
    admin = db.query(User).filter(User.username == "admin").first()
    analyst = db.query(User).filter(User.username == "analyst").first()
    developer = db.query(User).filter(User.username == "developer").first()
    employee = db.query(User).filter(User.username == "employee").first()

    devices = [
        ("dev-pc-01", "Laptop", developer.id if developer else None, "Ubuntu 24.04", DeviceStatus.TRUSTED),
        ("emp-pc-01", "Desktop", employee.id if employee else None, "Windows 11", DeviceStatus.TRUSTED),
        ("admin-pc-01", "Laptop", admin.id if admin else None, "Windows 11", DeviceStatus.TRUSTED),
        ("analyst-pc-01", "Laptop", analyst.id if analyst else None, "macOS 15", DeviceStatus.TRUSTED),
    ]
    for name, dtype, owner_id, os_name, status in devices:
        exists = db.query(Device).filter(Device.device_name == name).first()
        if exists:
            continue
        db.add(Device(device_name=name, device_type=dtype, owner_id=owner_id, os=os_name, status=status, trust_score=85.0))
    db.commit()


def seed_resources(db):
    db_asset = db.query(Asset).filter(Asset.hostname == "db-01").first()
    backup_asset = db.query(Asset).filter(Asset.hostname == "backup-01").first()
    file_asset = db.query(Asset).filter(Asset.hostname == "file-01").first()

    resources = [
        ("customer_data", "Customer PII and account records", DataClassification.CONFIDENTIAL, db_asset.id if db_asset else None),
        ("payroll_system", "Employee compensation and payroll records", DataClassification.RESTRICTED, file_asset.id if file_asset else None),
        ("application_db", "Primary application database", DataClassification.CONFIDENTIAL, db_asset.id if db_asset else None),
        ("backup_admin", "Backup system administration console", DataClassification.RESTRICTED, backup_asset.id if backup_asset else None),
        ("internal_wiki", "Internal documentation and knowledge base", DataClassification.INTERNAL, None),
        ("public_status_page", "Public-facing service status page", DataClassification.PUBLIC, None),
    ]
    for name, desc, classification, asset_id in resources:
        exists = db.query(Resource).filter(Resource.name == name).first()
        if exists:
            continue
        db.add(Resource(name=name, description=desc, classification=classification, asset_id=asset_id))
    db.commit()


def seed_policies(db):
    """
    Encodes the spec's worked least-privilege examples exactly:

      Employee:  READ customer_data      -> ALLOW
      Employee:  * payroll_system        -> BLOCK
      Developer: READ application_db     -> ALLOW
      Developer: * backup_admin          -> BLOCK

    Plus sensible surrounding rules so the demo dataset is coherent
    (analysts/admins have broader access; employees can't touch the
    app DB or backup admin; developers can't touch payroll).
    """
    policies = [
        # Employee
        ("EMPLOYEE", "customer_data", "READ", Decision.ALLOW, 40, "Employees may read customer data for support tasks."),
        ("EMPLOYEE", "internal_wiki", "READ", Decision.ALLOW, 0, "Internal docs open to all staff."),
        ("EMPLOYEE", "payroll_system", "READ", Decision.BLOCK, 0, "Employees have no access to payroll."),
        ("EMPLOYEE", "payroll_system", "WRITE", Decision.BLOCK, 0, "Employees have no access to payroll."),
        ("EMPLOYEE", "application_db", "READ", Decision.BLOCK, 0, "Employees have no access to the application database."),
        ("EMPLOYEE", "backup_admin", "ADMIN", Decision.BLOCK, 0, "Employees have no access to backup administration."),

        # Developer
        ("DEVELOPER", "application_db", "READ", Decision.ALLOW, 30, "Developers may read the application database."),
        ("DEVELOPER", "application_db", "WRITE", Decision.CHALLENGE, 60, "Writes to the application DB require step-up verification."),
        ("DEVELOPER", "internal_wiki", "READ", Decision.ALLOW, 0, "Internal docs open to all staff."),
        ("DEVELOPER", "backup_admin", "ADMIN", Decision.BLOCK, 0, "Developers have no access to backup administration."),
        ("DEVELOPER", "payroll_system", "READ", Decision.BLOCK, 0, "Developers have no access to payroll."),
        ("DEVELOPER", "customer_data", "READ", Decision.CHALLENGE, 50, "Developer access to customer data requires step-up verification."),

        # Security Analyst
        ("SECURITY_ANALYST", "customer_data", "READ", Decision.ALLOW, 30, "Analysts may read customer data for investigations."),
        ("SECURITY_ANALYST", "application_db", "READ", Decision.ALLOW, 30, "Analysts may read the application DB for investigations."),
        ("SECURITY_ANALYST", "backup_admin", "ADMIN", Decision.CHALLENGE, 70, "Backup admin access requires step-up verification, even for analysts."),
        ("SECURITY_ANALYST", "payroll_system", "READ", Decision.BLOCK, 0, "Analysts do not have standing payroll access."),
        ("SECURITY_ANALYST", "internal_wiki", "READ", Decision.ALLOW, 0, "Internal docs open to all staff."),

        # Admin
        ("ADMIN", "customer_data", "READ", Decision.ALLOW, 0, "Admins have full access."),
        ("ADMIN", "payroll_system", "READ", Decision.ALLOW, 20, "Admins have payroll access with baseline trust required."),
        ("ADMIN", "payroll_system", "WRITE", Decision.CHALLENGE, 60, "Payroll writes require step-up verification, even for admins."),
        ("ADMIN", "application_db", "READ", Decision.ALLOW, 0, "Admins have full access."),
        ("ADMIN", "backup_admin", "ADMIN", Decision.CHALLENGE, 50, "Backup administration requires step-up verification, even for admins."),
        ("ADMIN", "internal_wiki", "READ", Decision.ALLOW, 0, "Internal docs open to all staff."),
    ]
    for role, resource_name, action, decision, min_trust, reason in policies:
        exists = (
            db.query(Policy)
            .filter(Policy.role == role, Policy.resource_name == resource_name, Policy.action == action)
            .first()
        )
        if exists:
            continue
        db.add(Policy(
            role=role, resource_name=resource_name, action=action,
            default_decision=decision, min_trust_score=min_trust, reason=reason,
        ))
    db.commit()


def run_seed():
    init_db()
    db = SessionLocal()
    try:
        seed_assets(db)
        seed_users(db)
        seed_devices(db)
        seed_resources(db)
        seed_policies(db)
        print("Seed complete.")
        print(f"  Assets:    {db.query(Asset).count()}")
        print(f"  Users:     {db.query(User).count()}")
        print(f"  Devices:   {db.query(Device).count()}")
        print(f"  Resources: {db.query(Resource).count()}")
        print(f"  Policies:  {db.query(Policy).count()}")
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
