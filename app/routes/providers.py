from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from app.extensions import db
from app.models import Provider

providers_bp = Blueprint("providers", __name__)


@providers_bp.get("")
@jwt_required()
def list_providers():
    providers = db.session.execute(db.select(Provider).order_by(Provider.name)).scalars()
    return jsonify(
        providers=[
            {"id": str(p.id), "name": p.name, "alias": p.alias.name.lower()} for p in providers
        ]
    )
