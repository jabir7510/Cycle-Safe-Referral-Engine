"""
Seed script — populates the database with realistic test data.

Run with:
  docker-compose exec api python scripts/seed.py

Creates:
  - 20 root users
  - 30-40 level-1 users with valid referrals
  - 30-45 level-2 users with valid referrals
  - Fraud scenarios: cycle attempts, self-referrals, velocity breaches
"""
from __future__ import annotations

import asyncio
import random
import string
import os
import sys
import uuid
from decimal import Decimal
from sqlalchemy import delete, func, select

# Add the backend directory to sys.path so we can import `app.*`
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(current_dir)
if backend_dir not in sys.path:
    sys.path.append(backend_dir)

from faker import Faker
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings
from app.models.fraud_flag import FraudFlag, FraudType
from app.models.referral import Referral, ReferralStatus
from app.models.reward import RewardTransaction
from app.models.user import User, UserStatus
from app.security import hash_password
from app.services.reward_engine import RewardEngine

fake = Faker()
Faker.seed(42)
random.seed(42)

engine = create_async_engine(settings.DATABASE_URL, echo=False)
SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


def _make_code() -> str:
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=8))


async def _create_user_db(
    db: AsyncSession,
    *,
    email: str | None = None,
    name: str | None = None,
    referral_code: str | None = None,
    is_root: bool = False,
    referrer_id: uuid.UUID | None = None,
    status: UserStatus = UserStatus.ACTIVE,
) -> User:
    user = User(
        user_id=uuid.uuid4(),
        email=email or fake.unique.email(),
        name=name or fake.name(),
        referral_code=referral_code or _make_code(),
        referrer_id=referrer_id,
        is_root=is_root,
        status=status,
        password_hash=hash_password("Referral123!"),
    )
    db.add(user)
    await db.flush()
    return user


async def _create_valid_referral(db: AsyncSession, parent: User, child: User) -> None:
    referral = Referral(
        referral_id=uuid.uuid4(),
        new_user_id=child.user_id,
        referrer_id=parent.user_id,
        status=ReferralStatus.VALID,
        reward_propagated=True,
        is_primary=True,
    )
    db.add(referral)
    await db.flush()
    await RewardEngine(db).propagate(referral.referral_id, str(child.user_id), db)


async def main() -> None:
    print("🌱  Seeding referral-engine Postgres database...")

    async with SessionLocal() as db:
        # Ensure tables and indexes exist
        from app.db.postgres import Base  # noqa
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        # Reset demo tables so seeding is deterministic and visible.
        await db.execute(delete(RewardTransaction))
        await db.execute(delete(FraudFlag))
        await db.execute(delete(Referral))
        await db.execute(delete(User))
        await db.commit()

        showcase: dict[str, User] = {}
        showcase["alice"] = await _create_user_db(
            db,
            email="alice.root@example.com",
            name="Alice Root",
            referral_code="ALICE001",
            is_root=True,
        )
        showcase["eve"] = await _create_user_db(
            db,
            email="eve.root@example.com",
            name="Eve Root",
            referral_code="EVE00001",
            is_root=True,
        )
        showcase["victor"] = await _create_user_db(
            db,
            email="victor.velocity@example.com",
            name="Victor Velocity",
            referral_code="VELO0001",
            is_root=True,
        )
        await _create_user_db(
            db,
            email="admin@referral.example.com",
            name="Admin User",
            referral_code="ADMIN001",
            is_root=True,
        )

        bob = await _create_user_db(
            db,
            email="bob.branch@example.com",
            name="Bob Branch",
            referral_code="BOB00001",
            referrer_id=showcase["alice"].user_id,
        )
        carol = await _create_user_db(
            db,
            email="carol.chain@example.com",
            name="Carol Chain",
            referral_code="CAROL001",
            referrer_id=bob.user_id,
        )
        diana = await _create_user_db(
            db,
            email="diana.direct@example.com",
            name="Diana Direct",
            referral_code="DIANA001",
            referrer_id=showcase["alice"].user_id,
        )
        await _create_valid_referral(db, showcase["alice"], bob)
        await _create_valid_referral(db, bob, carol)
        await _create_valid_referral(db, showcase["alice"], diana)
        print("  ✅ Deterministic showcase chain created")

        # ── Phase 1: Root users ──────────────────────────────────────────
        roots: list[User] = [showcase["alice"], showcase["eve"], showcase["victor"]]
        for _ in range(17):
            u = await _create_user_db(db, is_root=True)
            roots.append(u)
        await db.flush()
        print(f"  ✅ {len(roots)} root users")

        # ── Phase 2: Level-1 users ───────────────────────────────────────
        level1: list[User] = []
        for parent in roots[:10]:
            for _ in range(random.randint(2, 4)):
                child = await _create_user_db(db, referrer_id=parent.user_id)
                level1.append(child)
                await _create_valid_referral(db, parent, child)
        await db.flush()
        print(f"  ✅ {len(level1)} level-1 users")

        # ── Phase 3: Level-2 users ───────────────────────────────────────
        level2: list[User] = []
        for parent in level1[:15]:
            for _ in range(random.randint(1, 3)):
                child = await _create_user_db(db, referrer_id=parent.user_id)
                level2.append(child)
                await _create_valid_referral(db, parent, child)
        await db.flush()
        print(f"  ✅ {len(level2)} level-2 users")

        # ── Phase 4: Fraud scenarios ─────────────────────────────────────
        cycle_probe = await _create_user_db(
            db,
            email="cycle.probe@example.com",
            name="Cycle Probe",
            referral_code="CYCLE001",
            status=UserStatus.FLAGGED,
            is_root=True,
        )
        db.add(
            Referral(
                referral_id=uuid.uuid4(),
                new_user_id=cycle_probe.user_id,
                referrer_id=carol.user_id,
                status=ReferralStatus.REJECTED_CYCLE,
                rejection_reason="Cycle detected in referral chain",
                cycle_path=str([str(cycle_probe.user_id), str(carol.user_id)]),
            )
        )
        db.add(
            FraudFlag(
                flag_id=uuid.uuid4(),
                user_id=cycle_probe.user_id,
                referrer_id=carol.user_id,
                flag_type=FraudType.CYCLE_ATTEMPT,
                details={"cycle_path": [str(cycle_probe.user_id), str(carol.user_id)]},
            )
        )

        self_probe = await _create_user_db(
            db,
            email="self.ref@example.com",
            name="Self Referral Probe",
            referral_code="SELF0001",
            is_root=True,
        )
        db.add(
            Referral(
                referral_id=uuid.uuid4(),
                new_user_id=self_probe.user_id,
                referrer_id=self_probe.user_id,
                status=ReferralStatus.REJECTED_SELF,
                rejection_reason="Self-referral attempt",
            )
        )
        db.add(
            FraudFlag(
                flag_id=uuid.uuid4(),
                user_id=self_probe.user_id,
                referrer_id=self_probe.user_id,
                flag_type=FraudType.SELF_REFERRAL,
                details={"user_id": str(self_probe.user_id)},
            )
        )

        duplicate_child = await _create_user_db(
            db,
            email="duplicate.child@example.com",
            name="Duplicate Child",
            referral_code="DUPL0001",
            referrer_id=showcase["eve"].user_id,
        )
        await _create_valid_referral(db, showcase["eve"], duplicate_child)
        db.add(
            FraudFlag(
                flag_id=uuid.uuid4(),
                user_id=duplicate_child.user_id,
                referrer_id=showcase["eve"].user_id,
                flag_type=FraudType.DUPLICATE_ATTEMPT,
                details={"pair": f"{duplicate_child.user_id}->{showcase['eve'].user_id}"},
            )
        )
        db.add(
            Referral(
                referral_id=uuid.uuid4(),
                new_user_id=duplicate_child.user_id,
                referrer_id=showcase["eve"].user_id,
                status=ReferralStatus.REJECTED_DUPLICATE,
                rejection_reason="Referral already exists between these users",
            )
        )

        # Cycle attempts
        for _ in range(4):
            u = await _create_user_db(db)
            u.status = UserStatus.FLAGGED
            u.is_root = True
            target = random.choice(roots)
            db.add(
                Referral(
                    referral_id=uuid.uuid4(),
                    new_user_id=u.user_id,
                    referrer_id=target.user_id,
                    status=ReferralStatus.REJECTED_CYCLE,
                    rejection_reason="Cycle detected in referral chain",
                    cycle_path=f"['{u.user_id}', '{target.user_id}']",
                )
            )
            db.add(
                FraudFlag(
                    flag_id=uuid.uuid4(),
                    user_id=u.user_id,
                    referrer_id=target.user_id,
                    flag_type=FraudType.CYCLE_ATTEMPT,
                    details={"cycle_path": [str(u.user_id), str(target.user_id)]},
                )
            )

        # Self-referrals
        for u in random.sample(level1, min(2, len(level1))):
            db.add(
                Referral(
                    referral_id=uuid.uuid4(),
                    new_user_id=u.user_id,
                    referrer_id=u.user_id,
                    status=ReferralStatus.REJECTED_SELF,
                    rejection_reason="Self-referral attempt",
                )
            )
            db.add(
                FraudFlag(
                    flag_id=uuid.uuid4(),
                    user_id=u.user_id,
                    referrer_id=u.user_id,
                    flag_type=FraudType.SELF_REFERRAL,
                    details={"user_id": str(u.user_id)},
                )
            )

        # Velocity breach
        spammer = showcase["victor"]
        for idx in range(3):
            new_u = await _create_user_db(db)
            db.add(
                Referral(
                    referral_id=uuid.uuid4(),
                    new_user_id=new_u.user_id,
                    referrer_id=spammer.user_id,
                    status=ReferralStatus.REJECTED_VELOCITY,
                    rejection_reason="Velocity limit exceeded",
                )
            )
            db.add(
                FraudFlag(
                    flag_id=uuid.uuid4(),
                    user_id=new_u.user_id,
                    referrer_id=spammer.user_id,
                    flag_type=FraudType.VELOCITY_BREACH,
                    details={"count": 6 + idx, "window": 60},
                )
            )

        await db.commit()
        print("  ✅ Fraud scenarios seeded")

    async with SessionLocal() as db:
        user_count = await db.scalar(select(func.count(User.user_id))) or 0
        referral_count = await db.scalar(select(func.count(Referral.referral_id))) or 0
        fraud_count = await db.scalar(select(func.count(FraudFlag.flag_id))) or 0
        reward_count = await db.scalar(select(func.count(RewardTransaction.tx_id))) or 0

    print(f"\n🎉 Seed complete!")
    print(f"   Users in DB:       {user_count}")
    print(f"   Referrals in DB:   {referral_count}")
    print(f"   Fraud flags in DB: {fraud_count}")
    print(f"   Rewards in DB:     {reward_count}")
    print("\nShowcase codes:")
    print("   Alice Root      → ALICE001")
    print("   Bob Branch      → BOB00001")
    print("   Carol Chain     → CAROL001")
    print("   Diana Direct    → DIANA001")
    print("   Eve Root        → EVE00001")
    print("   Victor Velocity → VELO0001")
    print("\nLogin credentials:")
    print("   admin@referral.example.com / Referral123!")
    print("   alice.root@example.com / Referral123!")
    print("\nSwagger docs → http://localhost:8000/docs")


if __name__ == "__main__":
    asyncio.run(main())
