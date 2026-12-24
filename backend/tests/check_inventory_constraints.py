
import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy.exc import IntegrityError

from backend.database.session import SessionLocal
from backend.models import (
    Organization,
    User,
    Branch,
    Category,
    Supplier,
    Product,
    InventoryBatch,
    StockMovement,
)
from backend.models.enums import (
    UserRole,
    InventoryBatchStatus,
    StockMovementType,
)


def expect_failure(db, description, record, expected_code):
    try:
        with db.begin_nested():
            db.add(record)
            db.flush()

    except IntegrityError as error:
        actual_code = error.orig.sqlstate

        assert actual_code == expected_code, (
            f"{description}: Expected {expected_code}, "
            f"but received {actual_code}"
        )

        print(f"PASS: {description}")

    else:
        raise AssertionError(
            f"FAIL: {description} - Invalid record accepted"
        )


def create_test_data(
    db, organization_name, branch_name,
    employee_name, product_name, supplier_name, suffix
):
    organization = Organization(
        name=organization_name,
        email=f"{organization_name.lower()}-{suffix}@example.com",
        business_type="Retail",
    )

    db.add(organization)
    db.flush()

    user = User(
        organization_id=organization.id,
        full_name=employee_name,
        email=f"{employee_name.lower()}-{suffix}@example.com",
        password_hash="TEST_ONLY_NOT_A_REAL_HASH",
        role=UserRole.MANAGER,
    )

    branch = Branch(
        organization_id=organization.id,
        name=branch_name,
        branch_code="B001",
        address="Test Address",
        city="Hyderabad",
        state="Telangana",
        postal_code="500081",
    )

    category = Category(
        organization_id=organization.id,
        name="Test Category",
    )

    supplier = Supplier(
        organization_id=organization.id,
        name=supplier_name,
    )

    db.add_all([user, branch, category, supplier])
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

    return organization, user, branch, supplier, product


def create_batch(org, branch, product, supplier, **overrides):
    values = {
        "organization_id": org.id,
        "branch_id": branch.id,
        "product_id": product.id,
        "supplier_id": supplier.id if supplier else None,
        "batch_number": "TEST-B001",
        "manufacturing_date": date(2026, 12, 24),
        "expiry_date": date(2026, 12, 29),
        "initial_quantity": Decimal("100.000"),
        "current_quantity": Decimal("100.000"),
        "reserved_quantity": Decimal("0.000"),
        "blocked_quantity": Decimal("0.000"),
        "purchase_price": Decimal("24.00"),
        "status": InventoryBatchStatus.AVAILABLE,
    }

    values.update(overrides)

    return InventoryBatch(**values)


def create_movement(org, batch, user, **overrides):
    values = {
        "organization_id": org.id,
        "inventory_batch_id": batch.id,
        "performed_by": user.id,
        "movement_type": StockMovementType.SALE,
        "quantity": Decimal("20.000"),
        "quantity_before": Decimal("100.000"),
        "quantity_after": Decimal("80.000"),
    }

    values.update(overrides)

    return StockMovement(**values)


def main():
    db = SessionLocal()

    try:
        suffix = uuid.uuid4().hex[:8]

        org1, user1, branch1, supplier1, product1 = (
            create_test_data(
                db,
                "FreshMart",
                "Madhapur",
                "Rupa",
                "Milk 500ml",
                "Heritage Distributor",
                suffix,
            )
        )

        org2, user2, branch2, supplier2, product2 = (
            create_test_data(
                db,
                "MedPlus",
                "Kondapur",
                "Ravi",
                "Vitamin Tablets",
                "Medical Distributor",
                suffix,
            )
        )

        print("PASS: Test organizations and related records created")

        print("\n--- INVENTORY BATCH TESTS ---\n")

        # Test 1: Valid inventory batch
        batch1 = create_batch(
            org1, branch1, product1, supplier1
        )

        db.add(batch1)
        db.flush()

        print("PASS: Valid inventory batch created")

        # Test 2: Valid batch belonging to another organization
        batch2 = create_batch(
            org2, branch2, product2, supplier2
        )

        db.add(batch2)
        db.flush()

        print("PASS: Second organization inventory batch created")

        # Test 3: Batch without supplier
        batch_without_supplier = create_batch(
            org1, branch1, product1, None,
            batch_number="OPENING-STOCK",
        )

        db.add(batch_without_supplier)
        db.flush()

        print("PASS: Inventory batch without supplier accepted")

        # Test 4: Fractional quantities
        fractional_batch = create_batch(
            org1, branch1, product1, supplier1,
            batch_number="FRACTIONAL-B001",
            initial_quantity=Decimal("25.500"),
            current_quantity=Decimal("25.500"),
        )

        db.add(fractional_batch)
        db.flush()

        print("PASS: Fractional inventory quantity accepted")

        # Test 5: Zero initial quantity
        expect_failure(
            db,
            "Zero initial quantity rejected",
            create_batch(
                org1, branch1, product1, supplier1,
                initial_quantity=Decimal("0"),
            ),
            "23514",
        )

        # Test 6: Negative current quantity
        expect_failure(
            db,
            "Negative current quantity rejected",
            create_batch(
                org1, branch1, product1, supplier1,
                current_quantity=Decimal("-10"),
            ),
            "23514",
        )

        # Test 7: Negative reserved quantity
        expect_failure(
            db,
            "Negative reserved quantity rejected",
            create_batch(
                org1, branch1, product1, supplier1,
                reserved_quantity=Decimal("-5"),
            ),
            "23514",
        )

        # Test 8: Negative blocked quantity
        expect_failure(
            db,
            "Negative blocked quantity rejected",
            create_batch(
                org1, branch1, product1, supplier1,
                blocked_quantity=Decimal("-5"),
            ),
            "23514",
        )

        # Test 9: Excess allocated quantity
        expect_failure(
            db,
            "Excess reserved and blocked quantity rejected",
            create_batch(
                org1, branch1, product1, supplier1,
                reserved_quantity=Decimal("80"),
                blocked_quantity=Decimal("30"),
            ),
            "23514",
        )

        # Test 10: Negative purchase price
        expect_failure(
            db,
            "Negative purchase price rejected",
            create_batch(
                org1, branch1, product1, supplier1,
                purchase_price=Decimal("-24.00"),
            ),
            "23514",
        )

        # Test 11: Invalid expiry date
        expect_failure(
            db,
            "Expiry before manufacturing date rejected",
            create_batch(
                org1, branch1, product1, supplier1,
                expiry_date=date(2026, 12, 20),
            ),
            "23514",
        )

        # Test 12: Cross-organization branch
        expect_failure(
            db,
            "Cross-organization branch rejected",
            create_batch(
                org1, branch2, product1, supplier1
            ),
            "23503",
        )

        # Test 13: Cross-organization product
        expect_failure(
            db,
            "Cross-organization product rejected",
            create_batch(
                org1, branch1, product2, supplier1
            ),
            "23503",
        )

        # Test 14: Cross-organization supplier
        expect_failure(
            db,
            "Cross-organization supplier rejected",
            create_batch(
                org1, branch1, product1, supplier2
            ),
            "23503",
        )

        # Test 15: Valid reserved and blocked quantities
        allocated_batch = create_batch(
            org1, branch1, product1, supplier1,
            current_quantity=Decimal("80"),
            reserved_quantity=Decimal("20"),
            blocked_quantity=Decimal("5"),
        )

        db.add(allocated_batch)
        db.flush()

        print("PASS: Valid reserved and blocked quantities accepted")

        # Test 16: Zero current quantity
        depleted_batch = create_batch(
            org1, branch1, product1, supplier1,
            current_quantity=Decimal("0"),
            status=InventoryBatchStatus.DEPLETED,
        )

        db.add(depleted_batch)
        db.flush()

        print("PASS: Depleted inventory batch accepted")

        print("\n--- STOCK MOVEMENT TESTS ---\n")

        # Test 17: Valid purchase movement
        purchase = create_movement(
            org1, batch1, user1,
            movement_type=StockMovementType.PURCHASE,
            quantity=Decimal("100"),
            quantity_before=Decimal("0"),
            quantity_after=Decimal("100"),
        )

        db.add(purchase)
        db.flush()

        print("PASS: Valid purchase movement accepted")

        # Test 18: Valid sale movement
        sale = create_movement(org1, batch1, user1)

        db.add(sale)
        db.flush()

        print("PASS: Valid sale movement accepted")

        # Test 19: Valid transfer-out movement
        transfer = create_movement(
            org1, batch1, user1,
            movement_type=StockMovementType.TRANSFER_OUT,
            quantity=Decimal("15"),
            quantity_before=Decimal("80"),
            quantity_after=Decimal("65"),
        )

        db.add(transfer)
        db.flush()

        print("PASS: Valid transfer-out movement accepted")

        # Test 20: Valid customer return
        customer_return = create_movement(
            org1, batch1, user1,
            movement_type=StockMovementType.CUSTOMER_RETURN,
            quantity=Decimal("5"),
            quantity_before=Decimal("65"),
            quantity_after=Decimal("70"),
        )

        db.add(customer_return)
        db.flush()

        print("PASS: Valid customer return movement accepted")

        # Test 21: Valid wastage movement
        wastage = create_movement(
            org1, batch1, user1,
            movement_type=StockMovementType.WASTAGE,
            quantity=Decimal("10"),
            quantity_before=Decimal("70"),
            quantity_after=Decimal("60"),
        )

        db.add(wastage)
        db.flush()

        print("PASS: Valid wastage movement accepted")

        # Test 22: Zero movement quantity
        expect_failure(
            db,
            "Zero movement quantity rejected",
            create_movement(
                org1, batch1, user1,
                quantity=Decimal("0"),
                quantity_after=Decimal("100"),
            ),
            "23514",
        )

        # Test 23: Negative movement quantity
        expect_failure(
            db,
            "Negative movement quantity rejected",
            create_movement(
                org1, batch1, user1,
                quantity=Decimal("-20"),
                quantity_after=Decimal("120"),
            ),
            "23514",
        )

        # Test 24: Negative quantity before movement
        expect_failure(
            db,
            "Negative quantity before movement rejected",
            create_movement(
                org1, batch1, user1,
                movement_type=StockMovementType.PURCHASE,
                quantity=Decimal("20"),
                quantity_before=Decimal("-10"),
                quantity_after=Decimal("10"),
            ),
            "23514",
        )

        # Test 25: Negative quantity after movement
        expect_failure(
            db,
            "Negative quantity after movement rejected",
            create_movement(
                org1, batch1, user1,
                quantity=Decimal("120"),
                quantity_after=Decimal("-20"),
            ),
            "23514",
        )

        # Test 26: Incorrect sale calculation
        expect_failure(
            db,
            "Incorrect sale quantity calculation rejected",
            create_movement(
                org1, batch1, user1,
                quantity_after=Decimal("90"),
            ),
            "23514",
        )

        # Test 27: Incorrect purchase direction
        expect_failure(
            db,
            "Purchase reducing stock rejected",
            create_movement(
                org1, batch1, user1,
                movement_type=StockMovementType.PURCHASE,
                quantity_after=Decimal("80"),
            ),
            "23514",
        )

        # Test 28: Incorrect sale direction
        expect_failure(
            db,
            "Sale increasing stock rejected",
            create_movement(
                org1, batch1, user1,
                quantity_after=Decimal("120"),
            ),
            "23514",
        )

        # Test 29: Cross-organization inventory batch
        expect_failure(
            db,
            "Cross-organization movement batch rejected",
            create_movement(org1, batch2, user1),
            "23503",
        )

        # Test 30: Cross-organization employee
        expect_failure(
            db,
            "Cross-organization movement user rejected",
            create_movement(org1, batch1, user2),
            "23503",
        )

        # Test 31: Nonexistent inventory batch
        expect_failure(
            db,
            "Nonexistent inventory batch rejected",
            create_movement(
                org1, batch1, user1,
                inventory_batch_id=uuid.uuid4(),
            ),
            "23503",
        )

        print("\nAll 31 inventory constraint tests passed!")

    finally:
        db.rollback()
        db.close()

        print("Test transaction rolled back successfully.")


if __name__ == "__main__":
    main()
