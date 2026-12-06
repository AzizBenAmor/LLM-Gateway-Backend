"""JWT setup: user loading and token revocation through a Redis denylist.

Logging out stores the token's jti in Redis until the token would have expired
anyway, so the denylist cleans itself up and no token table is needed.
"""

import time
import uuid

from flask import jsonify

from app.extensions import db, get_redis, jwt
from app.models import User

DENYLIST_PREFIX = "jwt:denylist:"


def revoke_token(jti: str, expires_at: int) -> None:
    """Deny a token until its expiry timestamp (seconds since epoch)."""
    ttl = expires_at - int(time.time())
    if ttl > 0:
        get_redis().set(f"{DENYLIST_PREFIX}{jti}", "1", ex=ttl)


def is_token_revoked(*jtis: str) -> bool:
    """True if any of the given jtis has been revoked."""
    return get_redis().exists(*(f"{DENYLIST_PREFIX}{jti}" for jti in jtis)) > 0


@jwt.user_identity_loader
def user_identity(user: User) -> str:
    return str(user.id)


@jwt.user_lookup_loader
def load_user(_jwt_header, jwt_data):
    try:
        user_id = uuid.UUID(jwt_data["sub"])
    except ValueError:
        return None
    return db.session.get(User, user_id)


@jwt.user_lookup_error_loader
def user_not_found(_jwt_header, _jwt_data):
    # The user was deleted after the token was issued.
    return jsonify(error="user_not_found", message="User no longer exists"), 401


@jwt.token_in_blocklist_loader
def check_if_token_revoked(_jwt_header, jwt_payload) -> bool:
    # An access token is also dead once its session's refresh token is revoked,
    # so logging out kills every access token issued from that login.
    jtis = [jwt_payload["jti"]]
    if "rjti" in jwt_payload:
        jtis.append(jwt_payload["rjti"])
    return is_token_revoked(*jtis)


@jwt.revoked_token_loader
def revoked_token(_jwt_header, _jwt_payload):
    return jsonify(error="token_revoked", message="Token has been revoked"), 401


@jwt.expired_token_loader
def expired_token(_jwt_header, _jwt_payload):
    return jsonify(error="token_expired", message="Token has expired"), 401


@jwt.invalid_token_loader
def invalid_token(reason):
    return jsonify(error="invalid_token", message=reason), 401


@jwt.unauthorized_loader
def missing_token(reason):
    return jsonify(error="authorization_required", message=reason), 401


@jwt.needs_fresh_token_loader
def fresh_token_required(_jwt_header, _jwt_payload):
    return jsonify(error="fresh_token_required", message="Please log in again"), 401
