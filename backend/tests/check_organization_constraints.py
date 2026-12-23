
import uuid

from sqlalchemy.exc import IntegrityError

from backend.database.session import SessionLocal
from backend.models import (
    Organization,
    User,
    Branch,
    UserBranchAssignment
)
from backend.models.enums import UserRole


def expect_failure(db, description, record, expected_code):
    try:
        with db.begin_nested():
            db.add(record)
            db.flush()

    except IntegrityError as error:
        actual_code = error.orig.sqlstate

        if actual_code != expected_code:
            raise

        print(f"PASS: {description} rejected")

    else:
        raise AssertionError(
            f"FAIL: {description} was allowed"
        )


def create_branch(organization_id, name, code):
    return Branch(
        organization_id=organization_id,
        name=name,
        branch_code=code,
        address="Test Address",
        city="Hyderabad",
        state="Telangana",
        postal_code="500081"
    )


def create_user(organization_id, name, email):
    return User(
        organization_id=organization_id,
        full_name=name,
        email=email,
        password_hash="TEST_ONLY_NOT_A_REAL_HASH",
        role=UserRole.MANAGER
    )


def run_tests():
    db = SessionLocal()
    suffix = uuid.uuid4().hex[:8]

    try:
        # Test 1: Create organizations

        freshmart = Organization(
            name="FreshMart Test",
            email=f"freshmart-{suffix}@example.com",
            business_type="Supermarket"
        )

        medplus = Organization(
            name="MedPlus Test",
            email=f"medplus-{suffix}@example.com",
            business_type="Pharmacy"
        )

        db.add_all([freshmart, medplus])
        db.flush()

        print("PASS 1: Two organizations created")


        # Test 2: Create valid users

        rupa = create_user(
            freshmart.id,
            "Rupa",
            f"rupa-{suffix}@example.com"
        )

        ravi = create_user(
            medplus.id,
            "Ravi",
            f"ravi-{suffix}@example.com"
        )

        db.add_all([rupa, ravi])
        db.flush()

        print("PASS 2: Valid users created")


        # Test 3: Duplicate email

        expect_failure(
            db,
            "3: Duplicate user email",
            create_user(
                medplus.id,
                "Duplicate User",
                rupa.email
            ),
            "23505"
        )


        # Test 4: Valid branches

        freshmart_mdp = create_branch(
            freshmart.id, "Madhapur", "MDP"
        )

        freshmart_kphb = create_branch(
            freshmart.id, "KPHB", "KPHB"
        )

        db.add_all([
            freshmart_mdp,
            freshmart_kphb
        ])

        db.flush()

        print("PASS 4: Valid branches created")


        # Test 5: Same code in another organization

        medplus_mdp = create_branch(
            medplus.id, "Madhapur", "MDP"
        )

        db.add(medplus_mdp)
        db.flush()

        print(
            "PASS 5: Same branch code in different "
            "organizations allowed"
        )


        # Test 6: Duplicate branch code

        expect_failure(
            db,
            "6: Duplicate branch code in same organization",
            create_branch(
                freshmart.id,
                "Duplicate Madhapur",
                "MDP"
            ),
            "23505"
        )


        # Test 7: Valid branch assignment

        assignment = UserBranchAssignment(
            organization_id=freshmart.id,
            user_id=rupa.id,
            branch_id=freshmart_mdp.id
        )

        db.add(assignment)
        db.flush()

        print("PASS 7: Valid branch assignment")


        # Test 8: Multiple branch assignments

        second_assignment = UserBranchAssignment(
            organization_id=freshmart.id,
            user_id=rupa.id,
            branch_id=freshmart_kphb.id
        )

        db.add(second_assignment)
        db.flush()

        print("PASS 8: Multiple branch assignments allowed")


        # Test 9: Duplicate branch assignment

        expect_failure(
            db,
            "9: Duplicate branch assignment",
            UserBranchAssignment(
                organization_id=freshmart.id,
                user_id=rupa.id,
                branch_id=freshmart_mdp.id
            ),
            "23505"
        )


        # Test 10: Cross-organization assignments

        expect_failure(
            db,
            "10a: Cross-organization branch assignment",
            UserBranchAssignment(
                organization_id=freshmart.id,
                user_id=rupa.id,
                branch_id=medplus_mdp.id
            ),
            "23503"
        )

        expect_failure(
            db,
            "10b: Cross-organization user assignment",
            UserBranchAssignment(
                organization_id=medplus.id,
                user_id=rupa.id,
                branch_id=medplus_mdp.id
            ),
            "23503"
        )


        # Test 11: Invalid organization ID

        expect_failure(
            db,
            "11: Invalid organization ID",
            create_user(
                uuid.uuid4(),
                "Invalid User",
                f"invalid-{suffix}@example.com"
            ),
            "23503"
        )

        print("\nAll database constraint tests passed!")

    finally:
        db.rollback()
        db.close()

        print("Test transaction rolled back.")
        print("Database session closed.")


if __name__ == "__main__":
    run_tests()
