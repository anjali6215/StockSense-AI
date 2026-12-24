
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy.exc import IntegrityError

from backend.database.session import SessionLocal

from backend.models import (
    Organization,
    User,
    Branch,
    Category,
    Product,
    InventoryBatch,
    StockTransfer,
    StockTransferItem,
    WastageRecord,
)

from backend.models.enums import (
    UserRole,
    InventoryBatchStatus,
    TransferStatus,
    WastageType,
    WastageStatus,
    DisposalMethod,
)


# Generate unique values for test records

def unique_suffix():
    return uuid4().hex[:10]


# Verify that an invalid record is rejected

def expect_failure(db, description, record, expected_code):

    try:
        with db.begin_nested():
            db.add(record)
            db.flush()

    except IntegrityError as error:

        actual_code = error.orig.sqlstate

        if actual_code != expected_code:
            raise AssertionError(
                f"{description}: Expected {expected_code}, "
                f"but received {actual_code}"
            ) from error

        print(f"PASS: {description}")

    else:
        raise AssertionError(
            f"FAIL: {description} was not rejected"
        )


# Verify that a valid record is accepted

def expect_success(db, description, record):

    db.add(record)
    db.flush()

    print(f"PASS: {description}")


# Create supporting test data

def create_test_data(db, organization_name, product_name):

    suffix = unique_suffix()

    organization = Organization(
        name=organization_name,
        email=f"org_{suffix}@example.com",
        business_type="Retail",
    )

    db.add(organization)
    db.flush()

    user = User(
        organization_id=organization.id,
        full_name="Test Manager",
        email=f"manager_{suffix}@example.com",
        password_hash="TEST_ONLY_NOT_A_REAL_HASH",
        role=UserRole.MANAGER,
    )

    source_branch = Branch(
        organization_id=organization.id,
        name="Source Branch",
        branch_code="B001",
        address="Test Address",
        city="Hyderabad",
        state="Telangana",
        postal_code="500081",
    )

    destination_branch = Branch(
        organization_id=organization.id,
        name="Destination Branch",
        branch_code="B002",
        address="Test Address",
        city="Hyderabad",
        state="Telangana",
        postal_code="500072",
    )

    category = Category(
        organization_id=organization.id,
        name="Test Category",
    )

    db.add_all([
        user,
        source_branch,
        destination_branch,
        category,
    ])

    db.flush()

    product = Product(
        organization_id=organization.id,
        category_id=category.id,
        name=product_name,
        sku="TEST001",
        unit="PIECE",
        selling_price=Decimal("30.00"),
        is_perishable=True,
        requires_expiry_tracking=True,
        shelf_life_days=5,
    )

    db.add(product)
    db.flush()

    batch = InventoryBatch(
        organization_id=organization.id,
        branch_id=source_branch.id,
        product_id=product.id,
        batch_number=f"BATCH-{suffix}",
        manufacturing_date=date(2026, 12, 24),
        expiry_date=date(2026, 12, 29),
        initial_quantity=Decimal("100.000"),
        current_quantity=Decimal("45.000"),
        reserved_quantity=Decimal("0.000"),
        blocked_quantity=Decimal("0.000"),
        purchase_price=Decimal("24.00"),
        status=InventoryBatchStatus.AVAILABLE,
    )

    db.add(batch)
    db.flush()

    now = datetime.now(timezone.utc)

    transfer = StockTransfer(
        organization_id=organization.id,
        transfer_number=f"TRF-{suffix}",
        source_branch_id=source_branch.id,
        destination_branch_id=destination_branch.id,
        requested_by=user.id,
        approved_by=user.id,
        dispatched_by=user.id,
        received_by=user.id,
        approved_at=now,
        dispatched_at=now,
        received_at=now,
        status=TransferStatus.COMPLETED,
    )

    db.add(transfer)
    db.flush()

    transfer_item = StockTransferItem(
        organization_id=organization.id,
        transfer_id=transfer.id,
        product_id=product.id,
        source_batch_id=batch.id,
        requested_quantity=Decimal("55.000"),
        approved_quantity=Decimal("55.000"),
        dispatched_quantity=Decimal("55.000"),
        received_quantity=Decimal("50.000"),
        damaged_quantity=Decimal("3.000"),
        missing_quantity=Decimal("2.000"),
        unit_cost=Decimal("24.00"),
    )

    db.add(transfer_item)
    db.flush()

    return {
        "organization": organization,
        "user": user,
        "branch": source_branch,
        "product": product,
        "batch": batch,
        "transfer_item": transfer_item,
    }


# Create a wastage record with default values

def create_wastage(data, **overrides):

    values = {
        "organization_id": data["organization"].id,
        "branch_id": data["branch"].id,
        "product_id": data["product"].id,
        "inventory_batch_id": data["batch"].id,
        "quantity": Decimal("20.000"),
        "wastage_type": WastageType.EXPIRED,
        "unit_cost": Decimal("24.00"),
        "loss_amount": Decimal("480.00"),
        "reported_by": data["user"].id,
        "status": WastageStatus.PENDING,
        "reason": "Database constraint testing",
    }

    values.update(overrides)

    return WastageRecord(**values)


def main():

    db = SessionLocal()

    try:

        print("\nCreating test data...\n")

        freshmart = create_test_data(
            db,
            "FreshMart Test",
            "Milk 500ml",
        )

        medplus = create_test_data(
            db,
            "MedPlus Test",
            "Vitamin Tablets",
        )

        now = datetime.now(timezone.utc)

        approval_details = {
            "approved_by": freshmart["user"].id,
            "approved_at": now,
        }

        disposal_details = {
            "disposal_method": DisposalMethod.DISCARDED,
            "disposed_at": now,
        }

        print("Starting wastage constraint tests...\n")

        # Test 1

        expect_success(
            db,
            "1. Valid pending wastage record",
            create_wastage(freshmart),
        )

        # Test 2

        expect_success(
            db,
            "2. Valid approved wastage record",
            create_wastage(
                freshmart,
                status=WastageStatus.APPROVED,
                **approval_details,
            ),
        )

        # Test 3

        expect_success(
            db,
            "3. Valid completed wastage record",
            create_wastage(
                freshmart,
                status=WastageStatus.COMPLETED,
                recovered_amount=Decimal("100.00"),
                disposal_cost=Decimal("50.00"),
                **approval_details,
                **disposal_details,
            ),
        )

        # Test 4

        expect_success(
            db,
            "4. Fractional wastage quantity",
            create_wastage(
                freshmart,
                quantity=Decimal("2.500"),
                loss_amount=Decimal("60.00"),
            ),
        )

        # Test 5

        expect_failure(
            db,
            "5. Zero wastage quantity rejected",
            create_wastage(
                freshmart,
                quantity=Decimal("0.000"),
                loss_amount=Decimal("0.00"),
            ),
            "23514",
        )

        # Test 6

        expect_failure(
            db,
            "6. Negative wastage quantity rejected",
            create_wastage(
                freshmart,
                quantity=Decimal("-5.000"),
            ),
            "23514",
        )

        # Test 7

        expect_failure(
            db,
            "7. Negative unit cost rejected",
            create_wastage(
                freshmart,
                unit_cost=Decimal("-24.00"),
            ),
            "23514",
        )

        # Test 8

        expect_failure(
            db,
            "8. Negative loss amount rejected",
            create_wastage(
                freshmart,
                loss_amount=Decimal("-480.00"),
            ),
            "23514",
        )

        # Test 9

        expect_failure(
            db,
            "9. Negative recovered amount rejected",
            create_wastage(
                freshmart,
                recovered_amount=Decimal("-100.00"),
            ),
            "23514",
        )

        # Test 10

        expect_failure(
            db,
            "10. Negative disposal cost rejected",
            create_wastage(
                freshmart,
                disposal_cost=Decimal("-50.00"),
            ),
            "23514",
        )

        # Test 11

        expect_failure(
            db,
            "11. Incorrect loss calculation rejected",
            create_wastage(
                freshmart,
                loss_amount=Decimal("500.00"),
            ),
            "23514",
        )

        # Test 12

        expect_failure(
            db,
            "12. Cross-organization branch rejected",
            create_wastage(
                freshmart,
                branch_id=medplus["branch"].id,
            ),
            "23503",
        )

        # Test 13

        expect_failure(
            db,
            "13. Cross-organization product rejected",
            create_wastage(
                freshmart,
                product_id=medplus["product"].id,
            ),
            "23503",
        )

        # Test 14

        expect_failure(
            db,
            "14. Cross-organization batch rejected",
            create_wastage(
                freshmart,
                inventory_batch_id=medplus["batch"].id,
            ),
            "23503",
        )

        # Test 15

        expect_failure(
            db,
            "15. Cross-organization reporter rejected",
            create_wastage(
                freshmart,
                reported_by=medplus["user"].id,
            ),
            "23503",
        )

        # Test 16

        expect_failure(
            db,
            "16. Cross-organization approver rejected",
            create_wastage(
                freshmart,
                status=WastageStatus.APPROVED,
                approved_by=medplus["user"].id,
                approved_at=now,
            ),
            "23503",
        )

        # Test 17

        expect_failure(
            db,
            "17. Approval without approver rejected",
            create_wastage(
                freshmart,
                status=WastageStatus.APPROVED,
                approved_at=now,
            ),
            "23514",
        )

        # Test 18

        expect_failure(
            db,
            "18. Approval without timestamp rejected",
            create_wastage(
                freshmart,
                status=WastageStatus.APPROVED,
                approved_by=freshmart["user"].id,
            ),
            "23514",
        )

        # Test 19

        expect_failure(
            db,
            "19. Completion without disposal method rejected",
            create_wastage(
                freshmart,
                status=WastageStatus.COMPLETED,
                disposed_at=now,
                **approval_details,
            ),
            "23514",
        )

        # Test 20

        expect_failure(
            db,
            "20. Completion without disposal time rejected",
            create_wastage(
                freshmart,
                status=WastageStatus.COMPLETED,
                disposal_method=DisposalMethod.DISCARDED,
                **approval_details,
            ),
            "23514",
        )

        # Test 21

        expect_failure(
            db,
            "21. Transport damage without transfer rejected",
            create_wastage(
                freshmart,
                wastage_type=WastageType.TRANSPORT_DAMAGE,
                quantity=Decimal("3.000"),
                loss_amount=Decimal("72.00"),
            ),
            "23514",
        )

        # Test 22

        expect_success(
            db,
            "22. Valid transport damage record",
            create_wastage(
                freshmart,
                wastage_type=WastageType.TRANSPORT_DAMAGE,
                transfer_item_id=freshmart["transfer_item"].id,
                quantity=Decimal("3.000"),
                loss_amount=Decimal("72.00"),
            ),
        )

        # Test 23

        expect_failure(
            db,
            "23. Cross-organization transfer rejected",
            create_wastage(
                freshmart,
                wastage_type=WastageType.TRANSPORT_DAMAGE,
                transfer_item_id=medplus["transfer_item"].id,
                quantity=Decimal("3.000"),
                loss_amount=Decimal("72.00"),
            ),
            "23503",
        )

        # Test 24

        expect_success(
            db,
            "24. Valid missing-stock record",
            create_wastage(
                freshmart,
                wastage_type=WastageType.MISSING,
                transfer_item_id=freshmart["transfer_item"].id,
                quantity=Decimal("2.000"),
                loss_amount=Decimal("48.00"),
            ),
        )

        # Test 25

        expect_success(
            db,
            "25. Valid rejected wastage record",
            create_wastage(
                freshmart,
                status=WastageStatus.REJECTED,
            ),
        )

        # Test 26

        expect_success(
            db,
            "26. Zero-cost wastage accepted",
            create_wastage(
                freshmart,
                unit_cost=Decimal("0.00"),
                loss_amount=Decimal("0.00"),
            ),
        )

        print("\nAll 26 wastage constraint tests passed!")

    finally:

        db.rollback()
        db.close()

        print("Test transaction rolled back.")
        print("Database session closed.")


if __name__ == "__main__":
    main()
