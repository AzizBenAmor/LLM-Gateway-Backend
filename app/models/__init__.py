# Import every model here so Flask-Migrate can detect it.
from app.models.preference import Preference

__all__ = ["Preference"]
