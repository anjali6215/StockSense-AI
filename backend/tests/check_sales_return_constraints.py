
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
    Product,
    InventoryBatch,
    Sale,
    SaleItem,
    SaleReturn,
    SaleReturnItem,
)

from backend.models.enums import (
    UserRole,
    InventoryBatchStatus,
    PaymentMethod,
    SaleStatus,
    ReturnItemCondition,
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
            f"received {actual_code}"
        )

        print(f"PASS: {description}")

    else:
        raise AssertionError(
            f"FAIL: {description} was incorrectly accepted"
        )


def expect_success(db, description, record):
    db.add(record)
    db.flush()

    print(f"PASS: {description}")

    return record


def create_test_data(db, organization_name, employee_name,
                     branch_name, product_name):

    suffix = uuid.uuid4().hex[:12]

    organization = Organization(
        name=organization_name,
        email=f"org_{suffix}@example.com",
        business_type="Retail",
    )

    db.add(organization)
    db.flush()

    user = User(
        organization_id=organization.id,
        full_name=employee_name,
        email=f"user_{suffix}@example.com",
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

    db.add_all([user, branch, category])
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
        branch_id=branch.id,
        product_id=product.id,
        batch_number="TEST-B001",
        manufacturing_date=date(2026, 12, 24),
        expiry_date=date(2026, 12, 29),
        initial_quantity=Decimal("100.000"),
        current_quantity=Decimal("100.000"),
        purchase_price=Decimal("24.00"),
        status=InventoryBatchStatus.AVAILABLE,
    )

    db.add(batch)
    db.flush()

    return organization, user, branch, product, batch


def create_sale(org, user, branch, **overrides):

    values = {
        "organization_id": org.id,
        "branch_id": branch.id,
        "sold_by": user.id,
        "invoice_number": f"INV-{uuid.uuid4().hex[:12]}",
        "subtotal": Decimal("150.00"),
        "discount_amount": Decimal("10.00"),
        "tax_amount": Decimal("5.00"),
        "total_amount": Decimal("145.00"),
        "payment_method": PaymentMethod.UPI,
        "status": SaleStatus.COMPLETED,
    }

    values.update(overrides)

    return Sale(**values)


def create_sale_item(org, sale, product, batch, **overrides):

    values = {
        "organization_id": org.id,
        "sale_id": sale.id,
        "product_id": product.id,
        "inventory_batch_id": batch.id,
        "quantity": Decimal("5.000"),
        "unit_price": Decimal("30.00"),
        "unit_cost": Decimal("24.00"),
        "discount_amount": Decimal("10.00"),
        "tax_amount": Decimal("5.00"),
        "line_total": Decimal("145.00"),
    }

    values.update(overrides)

    return SaleItem(**values)


def create_sale_return(org, sale, user, **overrides):

    values = {
        "organization_id": org.id,
        "sale_id": sale.id,
        "returned_by": user.id,
        "refund_amount": Decimal("58.00"),
        "reason": "Test customer return",
    }

    values.update(overrides)

    return SaleReturn(**values)


def create_return_item(org, sale_return, sale_item, **overrides):

    values = {
        "organization_id": org.id,
        "sale_return_id": sale_return.id,
        "sale_item_id": sale_item.id,
        "quantity": Decimal("2.000"),
        "refund_amount": Decimal("58.00"),
        "condition": ReturnItemCondition.RESALABLE,
        "restock_quantity": Decimal("2.000"),
    }

    values.update(overrides)

    return SaleReturnItem(**values)


def main():

    db = SessionLocal()

    try:

        print("\nCreating temporary test data...\n")

        org1, user1, branch1, product1, batch1 = (
            create_test_data(
                db,
                "FreshMart",
                "Rupa",
                "Madhapur",
                "Milk 500ml",
            )
        )

        org2, user2, branch2, product2, batch2 = (
            create_test_data(
                db,
                "MedPlus",
                "Ravi",
                "Kondapur",
                "Vitamin Tablets",
            )
        )

        # ==========================================
        # SECTION 1: SALES TESTS (12)
        # ==========================================

        print("\n--- SALES TESTS ---\n")

        sale1 = expect_success(
            db,
            "Valid sale accepted",
            create_sale(
                org1, user1, branch1,
                invoice_number="INV-001",
            ),
        )

        expect_failure(
            db,
            "Duplicate invoice in same organization rejected",
            create_sale(
                org1, user1, branch1,
                invoice_number="INV-001",
            ),
            "23505",
        )

        sale2 = expect_success(
            db,
            "Same invoice in different organization accepted",
            create_sale(
                org2, user2, branch2,
                invoice_number="INV-001",
            ),
        )

        expect_failure(
            db,
            "Negative subtotal rejected",
            create_sale(
                org1, user1, branch1,
                subtotal=Decimal("-150.00"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Negative discount rejected",
            create_sale(
                org1, user1, branch1,
                discount_amount=Decimal("-10.00"),
                total_amount=Decimal("165.00"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Negative tax rejected",
            create_sale(
                org1, user1, branch1,
                tax_amount=Decimal("-5.00"),
                total_amount=Decimal("135.00"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Negative total amount rejected",
            create_sale(
                org1, user1, branch1,
                total_amount=Decimal("-145.00"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Discount greater than subtotal rejected",
            create_sale(
                org1, user1, branch1,
                discount_amount=Decimal("200.00"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Incorrect invoice total rejected",
            create_sale(
                org1, user1, branch1,
                total_amount=Decimal("160.00"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Cross-organization sale branch rejected",
            create_sale(org1, user1, branch2),
            "23503",
        )

        expect_failure(
            db,
            "Cross-organization sale employee rejected",
            create_sale(org1, user2, branch1),
            "23503",
        )

        expect_success(
            db,
            "Zero-value sale accepted",
            create_sale(
                org1, user1, branch1,
                subtotal=Decimal("0.00"),
                discount_amount=Decimal("0.00"),
                tax_amount=Decimal("0.00"),
                total_amount=Decimal("0.00"),
            ),
        )

        # ==========================================
        # SECTION 2: SALE ITEM TESTS (13)
        # ==========================================

        print("\n--- SALE ITEM TESTS ---\n")

        item1 = expect_success(
            db,
            "Valid sale item accepted",
            create_sale_item(
                org1, sale1, product1, batch1
            ),
        )

        item2 = expect_success(
            db,
            "Second organization sale item accepted",
            create_sale_item(
                org2, sale2, product2, batch2
            ),
        )

        expect_failure(
            db,
            "Zero sale quantity rejected",
            create_sale_item(
                org1, sale1, product1, batch1,
                quantity=Decimal("0.000"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Negative sale quantity rejected",
            create_sale_item(
                org1, sale1, product1, batch1,
                quantity=Decimal("-5.000"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Negative unit price rejected",
            create_sale_item(
                org1, sale1, product1, batch1,
                unit_price=Decimal("-30.00"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Negative unit cost rejected",
            create_sale_item(
                org1, sale1, product1, batch1,
                unit_cost=Decimal("-24.00"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Negative item discount rejected",
            create_sale_item(
                org1, sale1, product1, batch1,
                discount_amount=Decimal("-10.00"),
                line_total=Decimal("165.00"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Negative item tax rejected",
            create_sale_item(
                org1, sale1, product1, batch1,
                tax_amount=Decimal("-5.00"),
                line_total=Decimal("135.00"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Excessive item discount rejected",
            create_sale_item(
                org1, sale1, product1, batch1,
                discount_amount=Decimal("200.00"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Incorrect line total rejected",
            create_sale_item(
                org1, sale1, product1, batch1,
                line_total=Decimal("200.00"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Cross-organization sale reference rejected",
            create_sale_item(
                org1, sale2, product1, batch1
            ),
            "23503",
        )

        expect_failure(
            db,
            "Cross-organization product rejected",
            create_sale_item(
                org1, sale1, product2, batch1
            ),
            "23503",
        )

        expect_failure(
            db,
            "Cross-organization inventory batch rejected",
            create_sale_item(
                org1, sale1, product1, batch2
            ),
            "23503",
        )

        # ==========================================
        # SECTION 3: SALE RETURN TESTS (5)
        # ==========================================

        print("\n--- SALE RETURN TESTS ---\n")

        return1 = expect_success(
            db,
            "Valid sale return accepted",
            create_sale_return(org1, sale1, user1),
        )

        return2 = expect_success(
            db,
            "Second organization sale return accepted",
            create_sale_return(org2, sale2, user2),
        )

        expect_failure(
            db,
            "Negative return refund rejected",
            create_sale_return(
                org1, sale1, user1,
                refund_amount=Decimal("-58.00"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Cross-organization original sale rejected",
            create_sale_return(org1, sale2, user1),
            "23503",
        )

        expect_failure(
            db,
            "Cross-organization return employee rejected",
            create_sale_return(org1, sale1, user2),
            "23503",
        )

        # ==========================================
        # SECTION 4: SALE RETURN ITEM TESTS (10)
        # ==========================================

        print("\n--- SALE RETURN ITEM TESTS ---\n")

        expect_success(
            db,
            "Valid resalable return item accepted",
            create_return_item(org1, return1, item1),
        )

        expect_success(
            db,
            "Damaged return with zero restock accepted",
            create_return_item(
                org1, return1, item1,
                quantity=Decimal("1.000"),
                refund_amount=Decimal("29.00"),
                condition=ReturnItemCondition.DAMAGED,
                restock_quantity=Decimal("0.000"),
            ),
        )

        expect_failure(
            db,
            "Zero return quantity rejected",
            create_return_item(
                org1, return1, item1,
                quantity=Decimal("0.000"),
                restock_quantity=Decimal("0.000"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Negative return quantity rejected",
            create_return_item(
                org1, return1, item1,
                quantity=Decimal("-2.000"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Negative item refund rejected",
            create_return_item(
                org1, return1, item1,
                refund_amount=Decimal("-58.00"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Negative restock quantity rejected",
            create_return_item(
                org1, return1, item1,
                restock_quantity=Decimal("-1.000"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Restock greater than returned quantity rejected",
            create_return_item(
                org1, return1, item1,
                restock_quantity=Decimal("5.000"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Restocking expired product rejected",
            create_return_item(
                org1, return1, item1,
                condition=ReturnItemCondition.EXPIRED,
                restock_quantity=Decimal("2.000"),
            ),
            "23514",
        )

        expect_failure(
            db,
            "Cross-organization return reference rejected",
            create_return_item(org1, return2, item1),
            "23503",
        )

        expect_failure(
            db,
            "Cross-organization original sale item rejected",
            create_return_item(org1, return1, item2),
            "23503",
        )

        print("\n==========================================")
        print("ALL 40 SALES AND RETURNS TESTS PASSED")
        print("==========================================")

    finally:
        db.rollback()
        db.close()

        print("\nTemporary test data rolled back.")
        print("Database session closed.")


if __name__ == "__main__":
    main()

