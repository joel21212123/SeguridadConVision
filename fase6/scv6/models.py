from datetime import datetime, timezone
from enum import Enum
from typing import Annotated
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator, SecretStr

class Role(str, Enum):
    admin = "admin"
    operator = "operator"
    viewer = "viewer"

class EventType(str, Enum):
    restricted_zone = "entrada_a_zona_restringida"
    aggression = "agresion_visible"
    weapon = "arma_visible"
    gunshot = "sonido_compatible_disparo"
    fall = "caida_visible"
    violence = "posible_incidente_violento"
    fall_zone = "posible_caida_en_zona"
    coverage = "cobertura_insuficiente"

class ReviewStatus(str, Enum):
    pending = "pendiente"
    reviewed = "revisado"
    dismissed = "descartado"

class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

class CameraCreate(StrictModel):
    site_id: UUID
    name: Annotated[str, Field(min_length=1, max_length=80)]
    # This is a logical device identifier, never a stream URL or password.
    device_code: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,60}$")]

class EventCreate(StrictModel):
    camera_id: UUID
    source_event_id: Annotated[str, Field(pattern=r"^[A-Za-z0-9_.:-]{1,128}$")]
    event_type: EventType
    observed_at: datetime
    score: Annotated[float | None, Field(ge=0.0, le=1.0, allow_inf_nan=False)] = None
    model_name: Annotated[str | None, Field(min_length=1, max_length=80)] = None
    @field_validator("observed_at")
    @classmethod
    def valid_time(cls, v: datetime):
        if v.tzinfo is None:
            raise ValueError("Debe incluir zona horaria")
        v = v.astimezone(timezone.utc)
        if v.year < 2000 or v.year > 2100:
            raise ValueError("Fecha fuera de rango")
        return v

class ReviewCreate(StrictModel):
    status: ReviewStatus
    note: Annotated[str, Field(min_length=1, max_length=500)]
    expected_version: Annotated[int, Field(ge=1)]
    @field_validator("status")
    @classmethod
    def terminal(cls, v):
        if v == ReviewStatus.pending:
            raise ValueError("La revisión debe ser terminal")
        return v

class Identity(StrictModel):
    user_id: UUID
    memberships: list[dict]

MAX_EVIDENCE = 2 * 1024 * 1024
MIME_SUFFIX = {"image/jpeg": "jpg", "image/png": "png"}

class LoginCreate(StrictModel):
    email: Annotated[str, Field(min_length=3, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")]
    password: SecretStr
    @field_validator("password")
    @classmethod
    def valid_password(cls,v):
        if not 1 <= len(v.get_secret_value()) <= 256: raise ValueError("Contraseña inválida")
        return v

class RefreshCreate(StrictModel):
    refresh_token: SecretStr
    @field_validator("refresh_token")
    @classmethod
    def valid_refresh(cls,v):
        if not 1 <= len(v.get_secret_value()) <= 4096: raise ValueError("Token inválido")
        return v
