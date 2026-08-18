"""
Authentication / identity verification.

For this layer, identity is resolved by looking up a username
against the users table (no password/session flow is in scope
per the spec — this is the Zero Trust IDENTITY building block,
not a full auth server). This keeps Layer 1 loosely coupled from
whatever auth provider (SSO, OAuth, etc.) Layer 2 or a future
frontend chooses to use — that provider only needs to resolve to
a username this layer recognizes.
"""

from sqlalchemy.orm import Session

from models.user import User


def verify_identity(db: Session, username: str) -> User | None:
    """
    Resolve a username to a known, active User record.
    Returns None if the user does not exist or is disabled --
    callers should treat that as "identity not verified".
    """
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        return None
    if not user.is_active:
        return None
    return user
