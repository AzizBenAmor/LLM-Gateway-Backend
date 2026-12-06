from flask import Blueprint, jsonify, request
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    current_user,
    decode_token,
    get_jwt,
    jwt_required,
)
from werkzeug.security import check_password_hash, generate_password_hash

from app.auth import revoke_token
from app.extensions import db
from app.models import User

auth_bp = Blueprint("auth", __name__)

# Checked when the username does not exist, so a failed login takes the same
# time whether or not the user exists (no username enumeration by timing).
_DUMMY_PASSWORD_HASH = generate_password_hash("dummy-password")


def _access_token_for(user: User, refresh_jti: str, refresh_exp: int) -> str:
    # The access token remembers its refresh token so one logout revokes both.
    return create_access_token(
        identity=user, additional_claims={"rjti": refresh_jti, "rexp": refresh_exp}
    )


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    username = data.get("username")
    password = data.get("password")
    if not isinstance(username, str) or not isinstance(password, str) or not username or not password:
        return jsonify(error="invalid_request", message="username and password are required"), 400

    user = db.session.execute(db.select(User).filter_by(username=username)).scalar_one_or_none()
    if user is None:
        check_password_hash(_DUMMY_PASSWORD_HASH, password)
        return jsonify(error="invalid_credentials", message="Invalid username or password"), 401
    if not user.check_password(password):
        return jsonify(error="invalid_credentials", message="Invalid username or password"), 401

    refresh_token = create_refresh_token(identity=user)
    refresh = decode_token(refresh_token)
    access_token = _access_token_for(user, refresh["jti"], refresh["exp"])
    return jsonify(access_token=access_token, refresh_token=refresh_token, user=user.to_dict())


@auth_bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    claims = get_jwt()
    access_token = _access_token_for(current_user, claims["jti"], claims["exp"])
    return jsonify(access_token=access_token)


@auth_bp.post("/logout")
@jwt_required()
def logout():
    claims = get_jwt()
    revoke_token(claims["jti"], claims["exp"])
    if "rjti" in claims:
        revoke_token(claims["rjti"], claims["rexp"])
    return jsonify(message="Logged out")


@auth_bp.get("/me")
@jwt_required()
def me():
    return jsonify(user=current_user.to_dict())
