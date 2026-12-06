"""Authentication endpoints; FastAPI dependency defaults are intentional."""
# ruff: noqa: B008

import hashlib
import hmac
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import (
    APIRouter,
    Cookie,
    Depends,
    Header,
    HTTPException,
    Request,
    Response,
    status,
)
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.dependencies import get_db
from app.models import AuditLog, Organization, Role, User, UserRole
from app.models.security import LoginAttempt, Permission, RolePermission, UserSession
from app.schemas import LoginRequest, LoginResponse, RegisterRequest, UserView

router = APIRouter(prefix="/api/auth", tags=["authentication"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")
password_hasher = PasswordHasher()
_DUMMY_PASSWORD_HASH = password_hasher.hash(secrets.token_urlsafe(32))


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _fingerprint(value: str) -> str:
    return hmac.new(settings.JWT_SECRET.encode("utf-8"), value.encode("utf-8"), hashlib.sha256).hexdigest()


def _login_is_throttled(identity_failures: int, ip_failures: int) -> bool:
    return identity_failures >= settings.LOGIN_MAX_FAILURES or ip_failures >= settings.LOGIN_IP_MAX_FAILURES


def _new_access_token(user: User, session_id: uuid.UUID) -> tuple[str, int]:
    now = datetime.now(UTC)
    expires = now + timedelta(minutes=settings.ACCESS_TOKEN_MINUTES)
    claims = {
        "sub": str(user.id),
        "org": str(user.organization_id),
        "sid": str(session_id),
        "iat": now,
        "exp": expires,
        "iss": "rizz-ai",
        "aud": "rizz-ai-api",
    }
    return jwt.encode(claims, settings.JWT_SECRET, algorithm="HS256"), settings.ACCESS_TOKEN_MINUTES * 60


def _set_refresh_cookies(response: Response, token: str, csrf: str, expires: datetime) -> None:
    secure = settings.APP_ENV == "production"
    response.set_cookie(
        "rizz_refresh", token, httponly=True, secure=secure,
        samesite="strict", path="/api/auth", expires=expires,
    )
    response.set_cookie(
        "rizz_csrf", csrf, httponly=False, secure=secure,
        samesite="strict", path="/", expires=expires,
    )


def _audit(db: Session, org_id: uuid.UUID, user_id: uuid.UUID | None, action: str, entity: str, entity_id: uuid.UUID | None = None) -> None:
    db.add(AuditLog(
        organization_id=org_id, user_id=user_id, action=action,
        entity_type=entity, entity_id=entity_id,
    ))


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, response: Response, request: Request, db: Session = Depends(get_db)):
    now = datetime.now(UTC)
    identity_hash = _fingerprint(f"{payload.organization_code.strip().lower()}:{payload.email.strip().lower()}")
    ip_hash = _fingerprint(request.client.host if request.client else "unknown")
    window_start = now - timedelta(minutes=settings.LOGIN_WINDOW_MINUTES)
    identity_failures = db.scalar(
        select(func.count(LoginAttempt.id)).where(
            LoginAttempt.succeeded.is_(False),
            LoginAttempt.attempted_at >= window_start,
            LoginAttempt.identity_hash == identity_hash,
        )
    ) or 0
    ip_failures = db.scalar(
        select(func.count(LoginAttempt.id)).where(
            LoginAttempt.succeeded.is_(False),
            LoginAttempt.attempted_at >= window_start,
            LoginAttempt.ip_hash == ip_hash,
        )
    ) or 0
    if _login_is_throttled(identity_failures, ip_failures):
        raise HTTPException(status_code=429, detail="Too many failed sign-in attempts. Try again later.")
    organization = db.scalar(select(Organization).where(
        Organization.code == payload.organization_code,
        Organization.is_active.is_(True),
    ))
    user = db.scalar(select(User).where(
        User.organization_id == organization.id if organization else False,
        User.email == payload.email.strip().lower(),
    )) if organization else None
    try:
        password_valid = password_hasher.verify(user.password_hash if user else _DUMMY_PASSWORD_HASH, payload.password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        password_valid = False
    valid = bool(user and user.is_active and password_valid)
    db.execute(delete(LoginAttempt).where(LoginAttempt.attempted_at < now - timedelta(days=30)))
    if not valid:
        db.add(LoginAttempt(identity_hash=identity_hash, ip_hash=ip_hash, attempted_at=now))
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid organization, email, or password")

    refresh = secrets.token_urlsafe(48)
    csrf = secrets.token_urlsafe(32)
    refresh_expiry = now + timedelta(days=settings.REFRESH_TOKEN_DAYS)
    session_record = UserSession(
        organization_id=user.organization_id,
        user_id=user.id,
        refresh_token_hash=_hash_token(refresh),
        family_id=uuid.uuid4(),
        expires_at=refresh_expiry,
    )
    db.add(session_record)
    _audit(db, user.organization_id, user.id, "auth.login", "user", user.id)
    db.commit()
    access, ttl = _new_access_token(user, session_record.id)
    _set_refresh_cookies(response, refresh, csrf, refresh_expiry)
    return LoginResponse(
        access_token=access,
        expires_in=ttl,
        csrf_token=csrf,
        user=UserView.model_validate(user),
    )


@router.post("/register", response_model=LoginResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, response: Response, db: Session = Depends(get_db)):
    """Create a new organization and its first administrator account."""
    if db.scalar(select(Organization.id).where(Organization.code == payload.organization_code)):
        raise HTTPException(status_code=409, detail="That organization code is already in use")

    now = datetime.now(UTC)
    organization = Organization(name=payload.organization_name, code=payload.organization_code)
    db.add(organization)
    db.flush()
    role = Role(
        organization_id=organization.id,
        name="Organization Administrator",
        description="Full organization administration",
    )
    user = User(
        organization_id=organization.id,
        full_name=payload.full_name,
        email=payload.email,
        password_hash=password_hasher.hash(payload.password),
        is_active=True,
    )
    db.add_all([role, user])
    db.flush()
    db.add(UserRole(organization_id=organization.id, user_id=user.id, role_id=role.id))
    for permission in db.scalars(select(Permission)).all():
        db.add(RolePermission(organization_id=organization.id, role_id=role.id, permission_name=permission.name))

    refresh = secrets.token_urlsafe(48)
    csrf = secrets.token_urlsafe(32)
    refresh_expiry = now + timedelta(days=settings.REFRESH_TOKEN_DAYS)
    session_record = UserSession(
        organization_id=organization.id,
        user_id=user.id,
        refresh_token_hash=_hash_token(refresh),
        family_id=uuid.uuid4(),
        expires_at=refresh_expiry,
    )
    db.add(session_record)
    _audit(db, organization.id, user.id, "organization.registered", "organization", organization.id)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="That organization code is already in use")

    access, ttl = _new_access_token(user, session_record.id)
    _set_refresh_cookies(response, refresh, csrf, refresh_expiry)
    return LoginResponse(
        access_token=access,
        expires_in=ttl,
        csrf_token=csrf,
        user=UserView.model_validate(user),
    )


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    unauthorized = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required", headers={"WWW-Authenticate": "Bearer"})
    try:
        claims = jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"], issuer="rizz-ai", audience="rizz-ai-api")
        user_id, org_id, session_id = uuid.UUID(claims["sub"]), uuid.UUID(claims["org"]), uuid.UUID(claims["sid"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise unauthorized
    active_session = db.scalar(select(UserSession.id).where(
        UserSession.id == session_id,
        UserSession.user_id == user_id,
        UserSession.organization_id == org_id,
        UserSession.revoked_at.is_(None),
        UserSession.expires_at > datetime.now(UTC),
    ))
    user = db.scalar(select(User).where(User.id == user_id, User.organization_id == org_id, User.is_active.is_(True)))
    organization = db.scalar(select(Organization.id).where(Organization.id == org_id, Organization.is_active.is_(True)))
    if not active_session or not user or not organization:
        raise unauthorized
    return user


def require_permission(permission: str):
    from app.models.security import RolePermission

    def dependency(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> User:
        allowed = db.scalar(
            select(RolePermission.permission_name)
            .join(Role, (Role.id == RolePermission.role_id) & (Role.organization_id == RolePermission.organization_id))
            .join(UserRole, (UserRole.role_id == Role.id) & (UserRole.organization_id == Role.organization_id))
            .where(
                UserRole.user_id == user.id,
                UserRole.organization_id == user.organization_id,
                RolePermission.permission_name == permission,
            ).limit(1)
        )
        if not allowed:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")
        return user
    return dependency


@router.get("/me", response_model=UserView)
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/refresh", response_model=LoginResponse)
def refresh_session(
    response: Response,
    db: Session = Depends(get_db),
    refresh_token: str | None = Cookie(default=None, alias="rizz_refresh"),
    csrf_cookie: str | None = Cookie(default=None, alias="rizz_csrf"),
    csrf_header: str | None = Header(default=None, alias="X-CSRF-Token"),
):
    if not refresh_token or not csrf_cookie or not csrf_header or not secrets.compare_digest(csrf_cookie, csrf_header):
        raise HTTPException(status_code=403, detail="CSRF validation failed")
    record = db.scalar(
        select(UserSession)
        .where(UserSession.refresh_token_hash == _hash_token(refresh_token))
        .with_for_update()
    )
    if record is None:
        raise HTTPException(status_code=401, detail="Invalid refresh session")
    if record.revoked_at is not None:
        db.execute(update(UserSession).where(UserSession.family_id == record.family_id).values(revoked_at=datetime.now(UTC)))
        db.commit()
        raise HTTPException(status_code=401, detail="Refresh token reuse detected; sessions revoked")
    now = datetime.now(UTC)
    if record.expires_at <= now:
        record.revoked_at = now
        db.commit()
        raise HTTPException(status_code=401, detail="Refresh session expired")
    user = db.scalar(select(User).where(User.id == record.user_id, User.organization_id == record.organization_id, User.is_active.is_(True)))
    org = db.scalar(select(Organization).where(Organization.id == record.organization_id, Organization.is_active.is_(True)))
    if not user or not org:
        record.revoked_at = now
        db.commit()
        raise HTTPException(status_code=401, detail="Account is unavailable")
    rotated = secrets.token_urlsafe(48)
    csrf = secrets.token_urlsafe(32)
    expiry = now + timedelta(days=settings.REFRESH_TOKEN_DAYS)
    successor = UserSession(
        organization_id=user.organization_id, user_id=user.id,
        refresh_token_hash=_hash_token(rotated), family_id=record.family_id,
        expires_at=expiry,
    )
    db.add(successor)
    db.flush()
    record.revoked_at = now
    record.replaced_by_id = successor.id
    _audit(db, user.organization_id, user.id, "auth.refresh", "user_session", record.id)
    db.commit()
    access, ttl = _new_access_token(user, successor.id)
    _set_refresh_cookies(response, rotated, csrf, expiry)
    return LoginResponse(access_token=access, expires_in=ttl, csrf_token=csrf, user=UserView.model_validate(user))


@router.post("/logout", status_code=204)
def logout(
    response: Response,
    db: Session = Depends(get_db),
    refresh_token: str | None = Cookie(default=None, alias="rizz_refresh"),
    csrf_cookie: str | None = Cookie(default=None, alias="rizz_csrf"),
    csrf_header: str | None = Header(default=None, alias="X-CSRF-Token"),
    user: User = Depends(get_current_user),
):
    if not csrf_cookie or not csrf_header or not secrets.compare_digest(csrf_cookie, csrf_header):
        raise HTTPException(status_code=403, detail="CSRF validation failed")
    now = datetime.now(UTC)
    if refresh_token:
        record = db.scalar(select(UserSession).where(
            UserSession.refresh_token_hash == _hash_token(refresh_token),
            UserSession.user_id == user.id,
            UserSession.organization_id == user.organization_id,
        ))
        if record and record.revoked_at is None:
            record.revoked_at = now
            _audit(db, user.organization_id, user.id, "auth.logout", "user_session", record.id)
            db.commit()
    response.delete_cookie("rizz_refresh", path="/api/auth", samesite="strict")
    response.delete_cookie("rizz_csrf", path="/", samesite="strict")


@router.post("/logout-all", status_code=204)
def logout_all(
    response: Response,
    csrf_cookie: str | None = Cookie(default=None, alias="rizz_csrf"),
    csrf_header: str | None = Header(default=None, alias="X-CSRF-Token"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not csrf_cookie or not csrf_header or not secrets.compare_digest(csrf_cookie, csrf_header):
        raise HTTPException(status_code=403, detail="CSRF validation failed")
    now = datetime.now(UTC)
    db.execute(
        update(UserSession)
        .where(
            UserSession.organization_id == user.organization_id,
            UserSession.user_id == user.id,
            UserSession.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )
    _audit(db, user.organization_id, user.id, "auth.logout_all", "user", user.id)
    db.commit()
    response.delete_cookie("rizz_refresh", path="/api/auth", samesite="strict")
    response.delete_cookie("rizz_csrf", path="/", samesite="strict")
