
import uuid
from decimal import Decimal

from sqlalchemy.exc import IntegrityError

from backend.database.session import SessionLocal
from backend.models import (
    Organization,
    Category,
    Supplier,
    Product,
    ProductSupplier,
)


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
                f"received {actual_code}"
            ) from error

        print(f"PASS: {description} rejected")

    else:
        raise AssertionError(
            f"FAIL: {description} was unexpectedly allowed"
        )


def create_product(
    organization_id,
    category_id,
    name,
    sku,
    **overrides
):
    values = {
        "organization_id": organization_id,
        "category_id": category_id,
        "name": name,
        "sku": sku,
        "unit": "PIECE",
        "selling_price": Decimal("30.00"),
        "is_perishable": False,
        "requires_expiry_tracking": False,
    }

    values.update(overrides)

    return Product(**values)


def create_mapping(
    organization_id,
    product_id,
    supplier_id,
    **overrides
):
    values = {
        "organization_id": organization_id,
        "product_id": product_id,
        "supplier_id": supplier_id,
        "purchase_price": Decimal("24.00"),
        "lead_time_days": 1,
        "minimum_order_quantity": Decimal("50.000"),
    }

    values.update(overrides)

    return ProductSupplier(**values)


def main():
    db = SessionLocal()
    suffix = uuid.uuid4().hex[:8]

    try:
        # Test 1: Create organizations

        freshmart = Organization(
            name=f"FreshMart-{suffix}",
            email=f"freshmart-{suffix}@example.com",
            business_type="SUPERMARKET"
        )

        medplus = Organization(
            name=f"MedPlus-{suffix}",
            email=f"medplus-{suffix}@example.com",
            business_type="PHARMACY"
        )

        db.add_all([freshmart, medplus])
        db.flush()

        print("PASS: Valid organizations created")

        # Test 2: Create categories

        dairy = Category(
            organization_id=freshmart.id,
            name="Dairy"
        )

        bakery = Category(
            organization_id=freshmart.id,
            name="Bakery"
        )

        healthcare = Category(
            organization_id=medplus.id,
            name="Healthcare"
        )

        db.add_all([dairy, bakery, healthcare])
        db.flush()

        print("PASS: Valid categories created")

        # Test 3: Duplicate category

        expect_failure(
            db,
            "Duplicate category in same organization",
            Category(
                organization_id=freshmart.id,
                name="Dairy"
            ),
            "23505"
        )

        # Test 4: Same category in another organization

        db.add(
            Category(
                organization_id=medplus.id,
                name="Dairy"
            )
        )

        db.flush()

        print(
            "PASS: Same category name in different "
            "organizations allowed"
        )

        # Test 5: Create suppliers

        supplier_a = Supplier(
            organization_id=freshmart.id,
            name="Supplier A"
        )

        supplier_b = Supplier(
            organization_id=freshmart.id,
            name="Supplier B"
        )

        supplier_c = Supplier(
            organization_id=medplus.id,
            name="Supplier C"
        )

        db.add_all([
            supplier_a,
            supplier_b,
            supplier_c
        ])

        db.flush()

        print("PASS: Valid suppliers created")

        # Test 6: Create products

        milk = create_product(
            freshmart.id,
            dairy.id,
            "Milk 500ml",
            "MLK001",
            unit="PACKET",
            is_perishable=True,
            requires_expiry_tracking=True,
            shelf_life_days=5
        )

        bread = create_product(
            freshmart.id,
            bakery.id,
            "Bread 400g",
            "BRD001",
            unit="PACKET",
            selling_price=Decimal("45.00"),
            is_perishable=True,
            requires_expiry_tracking=True,
            shelf_life_days=7
        )

        thermometer = create_product(
            medplus.id,
            healthcare.id,
            "Thermometer",
            "THM001",
            selling_price=Decimal("350.00")
        )

        db.add_all([milk, bread, thermometer])
        db.flush()

        print("PASS: Valid products created")

        # Test 7: Duplicate SKU

        expect_failure(
            db,
            "Duplicate SKU in same organization",
            create_product(
                freshmart.id,
                dairy.id,
                "Duplicate Milk",
                "MLK001"
            ),
            "23505"
        )

        # Test 8: Same SKU in another organization

        db.add(
            create_product(
                medplus.id,
                healthcare.id,
                "Healthcare Product",
                "MLK001"
            )
        )

        db.flush()

        print(
            "PASS: Same SKU in different "
            "organizations allowed"
        )

        # Test 9: Cross-organization category

        expect_failure(
            db,
            "Cross-organization category",
            create_product(
                freshmart.id,
                healthcare.id,
                "Invalid Product",
                "INVALID001"
            ),
            "23503"
        )

        # Test 10: Negative selling price

        expect_failure(
            db,
            "Negative selling price",
            create_product(
                freshmart.id,
                dairy.id,
                "Invalid Price Product",
                "INVALID002",
                selling_price=Decimal("-10.00")
            ),
            "23514"
        )

        # Test 11: Zero shelf life

        expect_failure(
            db,
            "Zero shelf life",
            create_product(
                freshmart.id,
                dairy.id,
                "Invalid Shelf Life Product",
                "INVALID003",
                shelf_life_days=0
            ),
            "23514"
        )

        # Test 12: Valid product-supplier mapping

        db.add(
            create_mapping(
                freshmart.id,
                milk.id,
                supplier_a.id
            )
        )

        db.flush()

        print("PASS: Valid product-supplier mapping created")

        # Test 13: Multiple suppliers for one product

        db.add(
            create_mapping(
                freshmart.id,
                milk.id,
                supplier_b.id,
                purchase_price=Decimal("22.00"),
                lead_time_days=3
            )
        )

        db.flush()

        print("PASS: Multiple suppliers for one product allowed")

        # Test 14: Multiple products for one supplier

        db.add(
            create_mapping(
                freshmart.id,
                bread.id,
                supplier_a.id,
                purchase_price=Decimal("35.00")
            )
        )

        db.flush()

        print("PASS: Multiple products for one supplier allowed")

        # Test 15: Duplicate mapping

        expect_failure(
            db,
            "Duplicate product-supplier mapping",
            create_mapping(
                freshmart.id,
                milk.id,
                supplier_a.id
            ),
            "23505"
        )

        # Test 16: Cross-organization product

        expect_failure(
            db,
            "Cross-organization product mapping",
            create_mapping(
                freshmart.id,
                thermometer.id,
                supplier_a.id
            ),
            "23503"
        )

        # Test 17: Cross-organization supplier

        expect_failure(
            db,
            "Cross-organization supplier mapping",
            create_mapping(
                freshmart.id,
                milk.id,
                supplier_c.id
            ),
            "23503"
        )

        # Test 18: Negative purchase price

        expect_failure(
            db,
            "Negative purchase price",
            create_mapping(
                freshmart.id,
                bread.id,
                supplier_b.id,
                purchase_price=Decimal("-5.00")
            ),
            "23514"
        )

        # Test 19: Negative lead time

        expect_failure(
            db,
            "Negative lead time",
            create_mapping(
                freshmart.id,
                bread.id,
                supplier_b.id,
                lead_time_days=-1
            ),
            "23514"
        )

        # Test 20: Zero minimum order quantity

        expect_failure(
            db,
            "Zero minimum order quantity",
            create_mapping(
                freshmart.id,
                bread.id,
                supplier_b.id,
                minimum_order_quantity=Decimal("0.000")
            ),
            "23514"
        )

        # Test 21: Fractional minimum order quantity

        rice = create_product(
            freshmart.id,
            dairy.id,
            "Test Rice",
            "RCE001",
            unit="KG",
            selling_price=Decimal("60.00")
        )

        db.add(rice)
        db.flush()

        db.add(
            create_mapping(
                freshmart.id,
                rice.id,
                supplier_b.id,
                minimum_order_quantity=Decimal("25.500")
            )
        )

        db.flush()

        print("PASS: Fractional minimum order quantity allowed")

        print("\nAll 21 database constraint tests passed!")

    finally:
        db.rollback()
        db.close()

        print("Test data rolled back successfully.")


if __name__ == "__main__":
    main()
