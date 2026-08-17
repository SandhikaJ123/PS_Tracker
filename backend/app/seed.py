"""Seed script: creates test users for all roles and sample access mappings."""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.core.database import SessionLocal
from app.models.user import User, UserRole, UserStatus
from app.models.client import Client
from app.models.access_mapping import AccessMapping
from app.auth.password import hash_password


SEED_USERS = [
    {"name": "Admin", "email": "admin@tracker.com", "password": "admin123", "role": UserRole.ADMIN},
    {"name": "Alice (AM)", "email": "alice.am@tracker.com", "password": "alice123", "role": UserRole.ACCOUNT_MANAGER},
    {"name": "Bob (VP)", "email": "bob.vp@tracker.com", "password": "bob123", "role": UserRole.VP},
    {"name": "Carol (CEO)", "email": "carol.ceo@tracker.com", "password": "carol123", "role": UserRole.CEO},
    {"name": "Dave (AM)", "email": "dave.am@tracker.com", "password": "dave123", "role": UserRole.ACCOUNT_MANAGER},
]


def seed_users():
    db = SessionLocal()
    try:
        created = []
        for u in SEED_USERS:
            existing = db.query(User).filter(User.email == u["email"]).first()
            if existing:
                print(f"  [exists] {u['role'].value}: {u['email']}")
                created.append(existing)
            else:
                user = User(
                    name=u["name"],
                    email=u["email"],
                    password_hash=hash_password(u["password"]),
                    role=u["role"],
                    status=UserStatus.ACTIVE,
                )
                db.add(user)
                db.flush()
                print(f"  [created] {u['role'].value}: {u['email']} / {u['password']}")
                created.append(user)
        db.commit()
        return created
    finally:
        db.close()


def seed_access_mappings():
    """Map AM Alice -> Client A only, VP Bob -> Client A + Client B, CEO Carol -> unrestricted (no mappings needed)."""
    db = SessionLocal()
    try:
        clients = db.query(Client).order_by(Client.name).all()
        if len(clients) < 2:
            print("\n  [skip] Need at least 2 clients to create access mappings.")
            print("         Create clients first, then re-run this script.")
            return

        client_a = clients[0]
        client_b = clients[1]

        alice = db.query(User).filter(User.email == "alice.am@tracker.com").first()
        bob = db.query(User).filter(User.email == "bob.vp@tracker.com").first()
        dave = db.query(User).filter(User.email == "dave.am@tracker.com").first()

        mappings_to_create = []
        if alice:
            mappings_to_create.append((alice, client_a))
        if bob:
            mappings_to_create.append((bob, client_a))
            mappings_to_create.append((bob, client_b))
        if dave:
            mappings_to_create.append((dave, client_b))

        for user, client in mappings_to_create:
            existing = db.query(AccessMapping).filter(
                AccessMapping.user_id == user.id,
                AccessMapping.client_id == client.id,
            ).first()
            if existing:
                print(f"  [exists] {user.name} -> {client.name}")
            else:
                db.add(AccessMapping(user_id=user.id, client_id=client.id))
                print(f"  [created] {user.name} -> {client.name}")

        db.commit()
    finally:
        db.close()


def main():
    print("=== Seeding Users ===")
    seed_users()
    print("\n=== Seeding Access Mappings ===")
    seed_access_mappings()
    print("\n=== Done ===")
    print("\nTest credentials:")
    print("  Admin:   admin@tracker.com / admin123       (sees everything)")
    print("  AM:      alice.am@tracker.com / alice123    (sees Client A only)")
    print("  VP:      bob.vp@tracker.com / bob123        (sees Client A + B)")
    print("  CEO:     carol.ceo@tracker.com / carol123   (sees everything)")
    print("  AM:      dave.am@tracker.com / dave123      (sees Client B only)")


if __name__ == "__main__":
    main()
