"""Create the first organization administrator after database migrations."""

import argparse
import getpass
import sys

from argon2 import PasswordHasher
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import SessionLocal
from app.models import AuditLog, Organization, Role, User, UserRole
from app.models.security import Permission, RolePermission


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--code", required=True, help="Unique organization code")
    parser.add_argument("--name", required=True, help="Organization display name")
    parser.add_argument("--admin-name", required=True, help="Initial administrator's full name")
    parser.add_argument("--admin-email", required=True, help="Initial administrator's email address")
    args = parser.parse_args()
    password = getpass.getpass("Initial administrator password (12+ characters): ")
    confirm = getpass.getpass("Confirm password: ")
    if len(password) < 12 or password != confirm:
        print("Passwords must match and contain at least 12 characters.", file=sys.stderr)
        return 2

    db = SessionLocal()
    try:
        if db.scalar(select(Organization.id).where(Organization.code == args.code)):
            print("Organization code already exists.", file=sys.stderr)
            return 2
        organization = Organization(name=args.name.strip(), code=args.code.strip())
        db.add(organization)
        db.flush()
        role = Role(organization_id=organization.id, name="Organization Administrator", description="Full organization administration")
        user = User(
            organization_id=organization.id,
            full_name=args.admin_name.strip(),
            email=args.admin_email.strip().lower(),
            password_hash=PasswordHasher().hash(password),
            is_active=True,
        )
        db.add_all([role, user])
        db.flush()
        db.add(UserRole(organization_id=organization.id, user_id=user.id, role_id=role.id))
        for permission in db.scalars(select(Permission)).all():
            db.add(RolePermission(organization_id=organization.id, role_id=role.id, permission_name=permission.name))
        db.add(AuditLog(organization_id=organization.id, user_id=user.id, action="organization.bootstrapped", entity_type="organization", entity_id=organization.id))
        db.commit()
        print(f"Created organization {organization.code!r} and initial administrator {user.email!r}.")
        return 0
    except SQLAlchemyError:
        db.rollback()
        print("Bootstrap failed. Check database connectivity and migration state.", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
