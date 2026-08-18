"""
Authorization primitives: role-based checks used by the access
control service. This module answers "is this role even
permitted to be evaluated for this kind of action" at a coarse
level; the fine-grained ALLOW/CHALLENGE/BLOCK decision (which
also factors in trust score) lives in services/access_service.py.
"""

from models.user import UserRole

# Coarse role hierarchy: higher-privilege roles implicitly satisfy
# checks written for lower-privilege roles. ADMIN and
# SECURITY_ANALYST are treated as parallel elevated roles (an
# analyst is not an admin, but both outrank DEVELOPER/EMPLOYEE for
# read-oriented security operations like audit visibility).
ELEVATED_ROLES = {UserRole.ADMIN, UserRole.SECURITY_ANALYST}


def is_elevated(role: UserRole) -> bool:
    return role in ELEVATED_ROLES


def role_matches(user_role: UserRole, required_role: UserRole) -> bool:
    """
    True if user_role satisfies a check written for required_role.
    ADMIN satisfies every check (break-glass administrative role).
    """
    if user_role == UserRole.ADMIN:
        return True
    return user_role == required_role
