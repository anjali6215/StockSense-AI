
from datetime import date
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
    TransferReceipt,
    TransferReceiptItem,
)

from backend.models.enums import (
    UserRole,
    InventoryBatchStatus,
    TransferStatus,
)


# Testing utilities

passed = 0


def expect_success(db, description, record):
    global passed

    db.add(record)
    db.flush()

    passed += 1
    print(f"PASS: {description}")

    return record


def expect_failure(db, description, record, expected_code):
    global passed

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

        passed += 1
        print(f"PASS: {description}")

    else:
        raise AssertionError(
            f"FAIL: {description} was unexpectedly accepted"
        )


# Create temporary organization data

def create_test_data(
    db,
    organization_name,
    source_name,
    destination_name,
    employee_name,
    product_name,
):
    suffix = uuid4().hex[:8]

    organization = Organization(
        name=organization_name,
        email=f"{suffix}@example.com",
        business_type="Retail",
    )

    db.add(organization)
    db.flush()

    user = User(
        organization_id=organization.id,
        full_name=employee_name,
        email=f"manager_{suffix}@example.com",
        password_hash="TEST_ONLY_NOT_A_REAL_HASH",
        role=UserRole.MANAGER,
    )

    source = Branch(
        organization_id=organization.id,
        name=source_name,
        branch_code="B001",
        address="Test source address",
        city="Hyderabad",
        state="Telangana",
        postal_code="500081",
    )

    destination = Branch(
        organization_id=organization.id,
        name=destination_name,
        branch_code="B002",
        address="Test destination address",
        city="Hyderabad",
        state="Telangana",
        postal_code="500072",
    )

    category = Category(
        organization_id=organization.id,
        name="Test Category",
    )

    db.add_all([user, source, destination, category])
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

    source_batch = InventoryBatch(
        organization_id=organization.id,
        branch_id=source.id,
        product_id=product.id,
        batch_number="TEST-B001",
        manufacturing_date=date(2026, 12, 24),
        expiry_date=date(2026, 12, 29),
        initial_quantity=Decimal("100.000"),
        current_quantity=Decimal("100.000"),
        purchase_price=Decimal("24.00"),
        status=InventoryBatchStatus.AVAILABLE,
    )

    destination_batch = InventoryBatch(
        organization_id=organization.id,
        branch_id=destination.id,
        product_id=product.id,
        batch_number="TEST-B001",
        manufacturing_date=date(2026, 12, 24),
        expiry_date=date(2026, 12, 29),
        initial_quantity=Decimal("50.000"),
        current_quantity=Decimal("50.000"),
        purchase_price=Decimal("24.00"),
        status=InventoryBatchStatus.AVAILABLE,
    )

    db.add_all([source_batch, destination_batch])
    db.flush()

    return {
        "organization": organization,
        "user": user,
        "source": source,
        "destination": destination,
        "product": product,
        "source_batch": source_batch,
        "destination_batch": destination_batch,
    }


# Stock transfer factory

def create_transfer(data, **overrides):
    values = {
        "organization_id": data["organization"].id,
        "transfer_number": f"TR-{uuid4().hex[:10]}",
        "source_branch_id": data["source"].id,
        "destination_branch_id": data["destination"].id,
        "requested_by": data["user"].id,
        "reason": "Reduce expiry risk",
        "status": TransferStatus.PENDING,
        "estimated_transport_cost": Decimal("200.00"),
    }

    values.update(overrides)

    return StockTransfer(**values)


# Stock transfer item factory

def create_transfer_item(data, transfer, **overrides):
    values = {
        "organization_id": data["organization"].id,
        "transfer_id": transfer.id,
        "product_id": data["product"].id,
        "source_batch_id": data["source_batch"].id,
        "requested_quantity": Decimal("60.000"),
        "approved_quantity": Decimal("55.000"),
        "dispatched_quantity": Decimal("55.000"),
        "received_quantity": Decimal("50.000"),
        "damaged_quantity": Decimal("3.000"),
        "missing_quantity": Decimal("2.000"),
        "unit_cost": Decimal("24.00"),
    }

    values.update(overrides)

    return StockTransferItem(**values)


# Transfer receipt factory

def create_receipt(data, transfer, **overrides):
    values = {
        "organization_id": data["organization"].id,
        "transfer_id": transfer.id,
        "received_by": data["user"].id,
        "notes": "Test receipt",
    }

    values.update(overrides)

    return TransferReceipt(**values)


# Transfer receipt item factory

def create_receipt_item(
    data,
    receipt,
    transfer_item,
    **overrides,
):
    values = {
        "organization_id": data["organization"].id,
        "receipt_id": receipt.id,
        "transfer_item_id": transfer_item.id,
        "destination_batch_id": data["destination_batch"].id,
        "accepted_quantity": Decimal("50.000"),
        "damaged_quantity": Decimal("3.000"),
        "missing_quantity": Decimal("2.000"),
    }

    values.update(overrides)

    return TransferReceiptItem(**values)


def main():
    db = SessionLocal()

    try:
        freshmart = create_test_data(
            db,
            "FreshMart",
            "Madhapur",
            "KPHB",
            "Rupa",
            "Milk 500ml",
        )

        medplus = create_test_data(
            db,
            "MedPlus",
            "Kondapur",
            "Ameerpet",
            "Ravi",
            "Vitamin Tablets",
        )

        # ==========================================
        # 1. STOCK TRANSFER TESTS
        # ==========================================

        print("\n--- STOCK TRANSFER TESTS ---")

        transfer1 = expect_success(
            db,
            "Valid FreshMart stock transfer",
            create_transfer(freshmart),
        )

        transfer2 = expect_success(
            db,
            "Valid MedPlus stock transfer",
            create_transfer(
                medplus,
                transfer_number=transfer1.transfer_number,
            ),
        )

        expect_failure(
            db,
            "Duplicate transfer number within organization rejected",
            create_transfer(
                freshmart,
                transfer_number=transfer1.transfer_number,
            ),
            "23505",
        )

        expect_failure(
            db,
            "Same source and destination branch rejected",
            create_transfer(
                freshmart,
                destination_branch_id=freshmart["source"].id,
            ),
            "23514",
        )

        expect_failure(
            db,
            "Negative estimated transport cost rejected",
            create_transfer(
                freshmart,
                estimated_transport_cost=Decimal("-100.00"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Negative actual transport cost rejected",
            create_transfer(
                freshmart,
                actual_transport_cost=Decimal("-100.00"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Cross-organization source branch rejected",
            create_transfer(
                freshmart,
                source_branch_id=medplus["source"].id,
            ),
            "23503",
        )

        expect_failure(
            db,
            "Cross-organization destination branch rejected",
            create_transfer(
                freshmart,
                destination_branch_id=medplus["destination"].id,
            ),
            "23503",
        )

        for field in [
            "requested_by",
            "approved_by",
            "dispatched_by",
            "received_by",
        ]:
            expect_failure(
                db,
                f"Cross-organization {field} rejected",
                create_transfer(
                    freshmart,
                    **{field: medplus["user"].id},
                ),
                "23503",
            )

        expect_success(
            db,
            "Optional transport costs can be NULL",
            create_transfer(
                freshmart,
                estimated_transport_cost=None,
                actual_transport_cost=None,
            ),
        )

        # ==========================================
        # 2. STOCK TRANSFER ITEM TESTS
        # ==========================================

        print("\n--- STOCK TRANSFER ITEM TESTS ---")

        item1 = expect_success(
            db,
            "Valid FreshMart stock transfer item",
            create_transfer_item(freshmart, transfer1),
        )

        item2 = expect_success(
            db,
            "Valid MedPlus stock transfer item",
            create_transfer_item(medplus, transfer2),
        )

        expect_failure(
            db,
            "Zero requested quantity rejected",
            create_transfer_item(
                freshmart,
                transfer1,
                requested_quantity=Decimal("0"),
                approved_quantity=Decimal("0"),
                dispatched_quantity=Decimal("0"),
                received_quantity=Decimal("0"),
                damaged_quantity=Decimal("0"),
                missing_quantity=Decimal("0"),
            ),
            "23514",
        )

        for field in [
            "approved_quantity",
            "dispatched_quantity",
            "received_quantity",
            "damaged_quantity",
            "missing_quantity",
            "unit_cost",
        ]:
            expect_failure(
                db,
                f"Negative {field} rejected",
                create_transfer_item(
                    freshmart,
                    transfer1,
                    **{field: Decimal("-1")},
                ),
                "23514",
            )

        expect_failure(
            db,
            "Approved quantity exceeds requested quantity",
            create_transfer_item(
                freshmart,
                transfer1,
                approved_quantity=Decimal("65"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Dispatched quantity exceeds approved quantity",
            create_transfer_item(
                freshmart,
                transfer1,
                dispatched_quantity=Decimal("56"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Reconciled quantity exceeds dispatched quantity",
            create_transfer_item(
                freshmart,
                transfer1,
                received_quantity=Decimal("51"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Cross-organization transfer rejected",
            create_transfer_item(
                freshmart,
                transfer2,
            ),
            "23503",
        )

        expect_failure(
            db,
            "Cross-organization product rejected",
            create_transfer_item(
                freshmart,
                transfer1,
                product_id=medplus["product"].id,
            ),
            "23503",
        )

        expect_failure(
            db,
            "Cross-organization source batch rejected",
            create_transfer_item(
                freshmart,
                transfer1,
                source_batch_id=medplus["source_batch"].id,
            ),
            "23503",
        )

        expect_success(
            db,
            "Valid fractional transfer quantity",
            create_transfer_item(
                freshmart,
                transfer1,
                requested_quantity=Decimal("10.500"),
                approved_quantity=Decimal("0"),
                dispatched_quantity=Decimal("0"),
                received_quantity=Decimal("0"),
                damaged_quantity=Decimal("0"),
                missing_quantity=Decimal("0"),
            ),
        )

        # ==========================================
        # 3. TRANSFER RECEIPT TESTS
        # ==========================================

        print("\n--- TRANSFER RECEIPT TESTS ---")

        receipt1 = expect_success(
            db,
            "Valid FreshMart transfer receipt",
            create_receipt(freshmart, transfer1),
        )

        receipt2 = expect_success(
            db,
            "Valid MedPlus transfer receipt",
            create_receipt(medplus, transfer2),
        )

        receipt3 = expect_success(
            db,
            "Multiple receipts for the same transfer allowed",
            create_receipt(freshmart, transfer1),
        )

        expect_failure(
            db,
            "Cross-organization receipt transfer rejected",
            create_receipt(freshmart, transfer2),
            "23503",
        )

        expect_failure(
            db,
            "Cross-organization receipt employee rejected",
            create_receipt(
                freshmart,
                transfer1,
                received_by=medplus["user"].id,
            ),
            "23503",
        )

        # ==========================================
        # 4. TRANSFER RECEIPT ITEM TESTS
        # ==========================================

        print("\n--- TRANSFER RECEIPT ITEM TESTS ---")

        expect_success(
            db,
            "Valid FreshMart receipt item",
            create_receipt_item(
                freshmart,
                receipt1,
                item1,
            ),
        )

        expect_success(
            db,
            "Valid MedPlus receipt item",
            create_receipt_item(
                medplus,
                receipt2,
                item2,
            ),
        )

        expect_failure(
            db,
            "Duplicate transfer item in same receipt rejected",
            create_receipt_item(
                freshmart,
                receipt1,
                item1,
            ),
            "23505",
        )

        expect_success(
            db,
            "Same transfer item in different receipt allowed",
            create_receipt_item(
                freshmart,
                receipt3,
                item1,
                accepted_quantity=Decimal("5"),
                damaged_quantity=Decimal("0"),
                missing_quantity=Decimal("0"),
            ),
        )

        for field in [
            "accepted_quantity",
            "damaged_quantity",
            "missing_quantity",
        ]:
            expect_failure(
                db,
                f"Negative receipt {field} rejected",
                create_receipt_item(
                    freshmart,
                    receipt1,
                    item1,
                    **{field: Decimal("-1")},
                ),
                "23514",
            )

        expect_failure(
            db,
            "All zero receipt quantities rejected",
            create_receipt_item(
                freshmart,
                receipt1,
                item1,
                accepted_quantity=Decimal("0"),
                damaged_quantity=Decimal("0"),
                missing_quantity=Decimal("0"),
                destination_batch_id=None,
            ),
            "23514",
        )

        expect_failure(
            db,
            "Accepted stock without destination batch rejected",
            create_receipt_item(
                freshmart,
                receipt1,
                item1,
                destination_batch_id=None,
            ),
            "23514",
        )

        expect_failure(
            db,
            "Destination batch without accepted stock rejected",
            create_receipt_item(
                freshmart,
                receipt1,
                item1,
                accepted_quantity=Decimal("0"),
            ),
            "23514",
        )

        damaged_receipt = create_receipt(freshmart, transfer1)
        db.add(damaged_receipt)
        db.flush()

        expect_success(
            db,
            "Damaged-only receipt without destination batch allowed",
            create_receipt_item(
                freshmart,
                damaged_receipt,
                item1,
                accepted_quantity=Decimal("0"),
                damaged_quantity=Decimal("3"),
                missing_quantity=Decimal("0"),
                destination_batch_id=None,
            ),
        )

        expect_failure(
            db,
            "Cross-organization receipt rejected",
            create_receipt_item(
                freshmart,
                receipt2,
                item1,
            ),
            "23503",
        )

        expect_failure(
            db,
            "Cross-organization transfer item rejected",
            create_receipt_item(
                freshmart,
                receipt1,
                item2,
            ),
            "23503",
        )

        
        # Create a fresh receipt to isolate the foreign key test

        cross_org_batch_receipt = create_receipt(
            freshmart,
            transfer1,
        )

        db.add(cross_org_batch_receipt)
        db.flush()

        expect_failure(
            db,
            "Cross-organization destination batch rejected",
            create_receipt_item(
                freshmart,
                cross_org_batch_receipt,
                item1,
                destination_batch_id=medplus["destination_batch"].id,
            ),
            "23503",
        )


        print("\n" + "=" * 55)
        print(f"TOTAL TESTS PASSED: {passed}")
        print("ALL STOCK TRANSFER CONSTRAINT TESTS PASSED")
        print("=" * 55)

    finally:
        db.rollback()
        db.close()

        print("Test transaction rolled back.")
        print("No temporary test records were committed.")


if __name__ == "__main__":
    main()
