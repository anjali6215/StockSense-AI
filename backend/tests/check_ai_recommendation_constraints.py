
from datetime import date, datetime, timedelta, timezone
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
    Supplier,
    InventoryBatch,
    StockTransfer,
    ForecastRun,
    DemandForecast,
    ExpiryRiskPrediction,
    DiscountRecommendation,
    PurchaseRecommendation,
    StockTransferRecommendation,
)

from backend.models.enums import (
    UserRole,
    InventoryBatchStatus,
    TransferStatus,
    ForecastRunStatus,
    RiskLevel,
    RecommendationStatus,
)


def expect_success(db, description, record):
    db.add(record)
    db.flush()

    print(f"PASS: {description}")

    return record


def expect_failure(
    db,
    description,
    record,
    expected_code,
    expected_constraint=None,
):
    try:
        with db.begin_nested():
            db.add(record)
            db.flush()

    except IntegrityError as error:
        actual_code = error.orig.sqlstate

        actual_constraint = (
            error.orig.diag.constraint_name
        )

        if actual_code != expected_code:
            raise AssertionError(
                f"{description}: "
                f"Expected error {expected_code}, "
                f"but received {actual_code}"
            ) from error

        if (
            expected_constraint is not None
            and actual_constraint != expected_constraint
        ):
            raise AssertionError(
                f"{description}: "
                f"Expected constraint {expected_constraint}, "
                f"but received {actual_constraint}"
            ) from error

        print(
            f"PASS: {description} "
            f"(Rejected with {actual_code})"
        )

    else:
        raise AssertionError(
            f"FAIL: {description} - "
            "Invalid record was accepted"
        )



def create_test_data(db):
    suffix = uuid4().hex[:8]

    now = datetime.now(timezone.utc)
    today = now.date()

    def create_organization_data(
        name,
        business_type,
        category_name,
        product_name,
        sku,
        supplier_name,
        destination_name,
        selling_price,
        purchase_price,
    ):
        # 1. Create organization
        organization = Organization(
            name=f"{name} Test {suffix}",
            email=f"{name.lower()}_{suffix}@example.com",
            phone="9876543210",
            business_type=business_type,
        )

        db.add(organization)
        db.flush()

        # 2. Create manager
        manager = User(
            organization_id=organization.id,
            full_name=f"{name} Manager",
            email=f"{name.lower()}_manager_{suffix}@example.com",
            password_hash="test-password-hash",
            role=UserRole.MANAGER,
        )

        db.add(manager)
        db.flush()

        # 3. Create source branch
        source_branch = Branch(
            organization_id=organization.id,
            name="Madhapur",
            branch_code="MDP001",
            address="Madhapur Main Road",
            city="Hyderabad",
            state="Telangana",
            postal_code="500081",
        )

        # 4. Create destination branch
        destination_branch = Branch(
            organization_id=organization.id,
            name=destination_name,
            branch_code="DST001",
            address=f"{destination_name} Main Road",
            city="Hyderabad",
            state="Telangana",
            postal_code="500072",
        )

        db.add_all([
            source_branch,
            destination_branch,
        ])
        db.flush()

        # 5. Create category
        category = Category(
            organization_id=organization.id,
            name=category_name,
            description="Category for AI constraint testing",
        )

        db.add(category)
        db.flush()

        # 6. Create product
        product = Product(
            organization_id=organization.id,
            category_id=category.id,
            name=product_name,
            sku=sku,
            unit="pack",
            selling_price=Decimal(selling_price),
            is_perishable=True,
            requires_expiry_tracking=True,
            shelf_life_days=5,
        )

        db.add(product)
        db.flush()

        # 7. Create supplier
        supplier = Supplier(
            organization_id=organization.id,
            name=supplier_name,
            contact_person="Test Supplier",
            email=f"supplier_{name.lower()}_{suffix}@example.com",
            phone="9876543211",
            city="Hyderabad",
            state="Telangana",
        )

        db.add(supplier)
        db.flush()

        # 8. Create inventory batch
        batch = InventoryBatch(
            organization_id=organization.id,
            branch_id=source_branch.id,
            product_id=product.id,
            supplier_id=supplier.id,
            batch_number=f"BATCH-{suffix}",
            manufacturing_date=today - timedelta(days=2),
            expiry_date=today + timedelta(days=3),
            initial_quantity=Decimal("100.000"),
            current_quantity=Decimal("100.000"),
            reserved_quantity=Decimal("0.000"),
            blocked_quantity=Decimal("0.000"),
            purchase_price=Decimal(purchase_price),
            received_at=now,
            status=InventoryBatchStatus.AVAILABLE,
        )

        db.add(batch)
        db.flush()

        # 9. Create an existing stock transfer request
        transfer = StockTransfer(
            organization_id=organization.id,
            transfer_number=f"TRF-{suffix}",
            source_branch_id=source_branch.id,
            destination_branch_id=destination_branch.id,
            requested_by=manager.id,
            reason="Test stock transfer request",
            status=TransferStatus.PENDING,
            estimated_transport_cost=Decimal("200.00"),
            expected_arrival_at=now + timedelta(days=1),
        )

        db.add(transfer)
        db.flush()

        return {
            "organization": organization,
            "manager": manager,
            "source_branch": source_branch,
            "destination_branch": destination_branch,
            "category": category,
            "product": product,
            "supplier": supplier,
            "batch": batch,
            "transfer": transfer,
        }

    # Organization A
    freshmart = create_organization_data(
        name="FreshMart",
        business_type="Retail",
        category_name="Dairy",
        product_name="Milk 500ml",
        sku="MLK001",
        supplier_name="Fresh Dairy Supplier",
        destination_name="KPHB",
        selling_price="30.00",
        purchase_price="24.00",
    )

    # Organization B
    medplus = create_organization_data(
        name="MedPlus",
        business_type="Pharmacy",
        category_name="Medicines",
        product_name="Vitamin Tablets",
        sku="VIT001",
        supplier_name="Medical Supplies",
        destination_name="Kukatpally",
        selling_price="100.00",
        purchase_price="75.00",
    )

    print("Sample test data created successfully")

    return {
        "freshmart": freshmart,
        "medplus": medplus,
        "now": now,
        "today": today,
    }
    

def test_forecast_runs(db, data):
    print("\n--- ForecastRun Constraint Tests ---")

    freshmart = data["freshmart"]
    medplus = data["medplus"]

    now = data["now"]
    today = data["today"]

    def make_run(**overrides):
        values = {
            "organization_id": freshmart["organization"].id,
            "model_name": "RandomForestRegressor",
            "model_version": "1.0.0",
            "training_cutoff_date": today - timedelta(days=1),
            "status": ForecastRunStatus.COMPLETED,
            "started_at": now - timedelta(minutes=10),
            "completed_at": now,
            "error_message": None,
        }

        values.update(overrides)

        return ForecastRun(**values)

    # Test 1
    freshmart_run = expect_success(
        db,
        "Valid completed forecast run",
        make_run(),
    )

    # Test 2
    expect_success(
        db,
        "Valid pending forecast run",
        make_run(
            status=ForecastRunStatus.PENDING,
            started_at=None,
            completed_at=None,
        ),
    )

    # Test 3
    expect_success(
        db,
        "Valid running forecast run",
        make_run(
            status=ForecastRunStatus.RUNNING,
            completed_at=None,
        ),
    )

    # Test 4
    expect_success(
        db,
        "Valid failed forecast run",
        make_run(
            status=ForecastRunStatus.FAILED,
            error_message="Insufficient training data",
        ),
    )

    # Test 5
    expect_failure(
        db,
        "Running forecast without start time",
        make_run(
            status=ForecastRunStatus.RUNNING,
            started_at=None,
            completed_at=None,
        ),
        "23514",
        "ck_forecast_runs_start_valid",
    )

    # Test 6
    expect_failure(
        db,
        "Completed forecast without completion time",
        make_run(completed_at=None),
        "23514",
        "ck_forecast_runs_completion_valid",
    )

    # Test 7
    expect_failure(
        db,
        "Pending forecast with completion time",
        make_run(
            status=ForecastRunStatus.PENDING,
            started_at=None,
        ),
        "23514",
        "ck_forecast_runs_unfinished_valid",
    )

    # Test 8
    expect_failure(
        db,
        "Completion time before start time",
        make_run(
            completed_at=now - timedelta(minutes=20),
        ),
        "23514",
        "ck_forecast_runs_valid_timestamps",
    )

    # Test 9
    expect_failure(
        db,
        "Failed forecast without error message",
        make_run(
            status=ForecastRunStatus.FAILED,
            error_message=None,
        ),
        "23514",
        "ck_forecast_runs_error_valid",
    )

    # Test 10
    expect_failure(
        db,
        "Failed forecast with empty error message",
        make_run(
            status=ForecastRunStatus.FAILED,
            error_message="   ",
        ),
        "23514",
        "ck_forecast_runs_error_valid",
    )

    # Test 11
    expect_failure(
        db,
        "Forecast run with nonexistent organization",
        make_run(organization_id=uuid4()),
        "23503",
    )

    # Supporting forecast run for organization B
    medplus_run = make_run(
        organization_id=medplus["organization"].id,
    )

    db.add(medplus_run)
    db.flush()

    data["freshmart_run"] = freshmart_run
    data["medplus_run"] = medplus_run

    print("ForecastRun tests completed: 11/11")



def test_demand_forecasts(db, data):
    print("\n--- DemandForecast Constraint Tests ---")

    freshmart = data["freshmart"]
    medplus = data["medplus"]

    today = data["today"]

    freshmart_run = data["freshmart_run"]
    medplus_run = data["medplus_run"]

    def make_forecast(**overrides):
        values = {
            "organization_id": freshmart["organization"].id,
            "branch_id": freshmart["source_branch"].id,
            "product_id": freshmart["product"].id,
            "forecast_run_id": freshmart_run.id,
            "forecast_date": today + timedelta(days=1),
            "predicted_quantity": Decimal("12.000"),
            "lower_bound": Decimal("8.000"),
            "upper_bound": Decimal("16.000"),
            "model_name": "RandomForestRegressor",
            "model_version": "1.0.0",
        }

        values.update(overrides)

        return DemandForecast(**values)

    # Test 1
    forecast = expect_success(
        db,
        "Valid demand forecast",
        make_forecast(),
    )

    # Test 2
    expect_success(
        db,
        "Forecast without prediction bounds",
        make_forecast(
            forecast_date=today + timedelta(days=2),
            lower_bound=None,
            upper_bound=None,
        ),
    )

    # Test 3
    expect_success(
        db,
        "Zero predicted demand",
        make_forecast(
            forecast_date=today + timedelta(days=3),
            predicted_quantity=Decimal("0.000"),
            lower_bound=Decimal("0.000"),
            upper_bound=Decimal("0.000"),
        ),
    )

    # Use an unused forecast date for invalid records
    invalid_date = today + timedelta(days=4)

    # Test 4
    expect_failure(
        db,
        "Negative predicted demand",
        make_forecast(
            forecast_date=invalid_date,
            predicted_quantity=Decimal("-10.000"),
            lower_bound=None,
            upper_bound=None,
        ),
        "23514",
        "ck_demand_forecasts_quantity_nonnegative",
    )

    # Test 5
    expect_failure(
        db,
        "Negative lower bound",
        make_forecast(
            forecast_date=invalid_date,
            lower_bound=Decimal("-5.000"),
        ),
        "23514",
        "ck_demand_forecasts_lower_nonnegative",
    )

    # Test 6
    expect_failure(
        db,
        "Negative upper bound",
        make_forecast(
            forecast_date=invalid_date,
            predicted_quantity=Decimal("0.000"),
            lower_bound=Decimal("0.000"),
            upper_bound=Decimal("-5.000"),
        ),
        "23514",
    )

    # Test 7
    expect_failure(
        db,
        "Lower bound above predicted quantity",
        make_forecast(
            forecast_date=invalid_date,
            lower_bound=Decimal("15.000"),
        ),
        "23514",
        "ck_demand_forecasts_lower_valid",
    )

    # Test 8
    expect_failure(
        db,
        "Upper bound below predicted quantity",
        make_forecast(
            forecast_date=invalid_date,
            upper_bound=Decimal("10.000"),
        ),
        "23514",
        "ck_demand_forecasts_upper_valid",
    )

    # Test 9
    expect_failure(
        db,
        "Only lower bound provided",
        make_forecast(
            forecast_date=invalid_date,
            upper_bound=None,
        ),
        "23514",
        "ck_demand_forecasts_bounds_complete",
    )

    # Test 10
    expect_failure(
        db,
        "Only upper bound provided",
        make_forecast(
            forecast_date=invalid_date,
            lower_bound=None,
        ),
        "23514",
        "ck_demand_forecasts_bounds_complete",
    )

    # Test 11
    expect_failure(
        db,
        "Duplicate demand forecast",
        make_forecast(),
        "23505",
        "uq_demand_forecasts_run_branch_product_date",
    )

    # Test 12
    expect_failure(
        db,
        "Cross-organization forecast branch",
        make_forecast(
            forecast_date=invalid_date,
            branch_id=medplus["source_branch"].id,
        ),
        "23503",
        "fk_demand_forecasts_organization_branch",
    )

    # Test 13
    expect_failure(
        db,
        "Cross-organization forecast product",
        make_forecast(
            forecast_date=invalid_date,
            product_id=medplus["product"].id,
        ),
        "23503",
        "fk_demand_forecasts_organization_product",
    )

    # Test 14
    expect_failure(
        db,
        "Cross-organization forecast run",
        make_forecast(
            forecast_date=invalid_date,
            forecast_run_id=medplus_run.id,
        ),
        "23503",
        "fk_demand_forecasts_organization_run",
    )

    # Test 15
    expect_failure(
        db,
        "Nonexistent forecast run",
        make_forecast(
            forecast_date=invalid_date,
            forecast_run_id=uuid4(),
        ),
        "23503",
        "fk_demand_forecasts_organization_run",
    )

    data["freshmart_forecast"] = forecast

    print("DemandForecast tests completed: 15/15")




def test_expiry_risk_predictions(db, data):
    print("\n--- ExpiryRiskPrediction Constraint Tests ---")

    freshmart = data["freshmart"]
    medplus = data["medplus"]

    now = data["now"]
    today = data["today"]

    freshmart_run = data["freshmart_run"]
    medplus_run = data["medplus_run"]

    # Create additional forecast runs to avoid
    # duplicate prediction constraint violations.
    def create_additional_run():
        run = ForecastRun(
            organization_id=freshmart["organization"].id,
            model_name="RandomForestRegressor",
            model_version="1.0.0",
            training_cutoff_date=today - timedelta(days=1),
            status=ForecastRunStatus.COMPLETED,
            started_at=now - timedelta(minutes=10),
            completed_at=now,
        )

        db.add(run)
        db.flush()

        return run

    zero_stock_run = create_additional_run()
    critical_risk_run = create_additional_run()
    invalid_test_run = create_additional_run()

    def make_prediction(**overrides):
        values = {
            "organization_id": freshmart["organization"].id,
            "inventory_batch_id": freshmart["batch"].id,
            "forecast_run_id": freshmart_run.id,
            "stock_quantity": Decimal("100.000"),
            "days_until_expiry": 3,
            "expected_sales": Decimal("30.000"),
            "predicted_wastage_quantity": Decimal("70.000"),
            "risk_percentage": Decimal("70.00"),
            "risk_level": RiskLevel.HIGH,
            "unit_cost": Decimal("24.00"),
            "estimated_loss": Decimal("1680.00"),
            "generated_at": now,
        }

        values.update(overrides)

        return ExpiryRiskPrediction(**values)

    # Test 1
    freshmart_prediction = expect_success(
        db,
        "Valid high-risk prediction",
        make_prediction(),
    )

    # Test 2
    expect_success(
        db,
        "Valid zero-stock prediction",
        make_prediction(
            forecast_run_id=zero_stock_run.id,
            stock_quantity=Decimal("0.000"),
            expected_sales=Decimal("0.000"),
            predicted_wastage_quantity=Decimal("0.000"),
            risk_percentage=Decimal("0.00"),
            risk_level=RiskLevel.NONE,
            estimated_loss=Decimal("0.00"),
        ),
    )

    # Test 3
    expect_success(
        db,
        "Valid critical-risk prediction",
        make_prediction(
            forecast_run_id=critical_risk_run.id,
            expected_sales=Decimal("0.000"),
            predicted_wastage_quantity=Decimal("100.000"),
            risk_percentage=Decimal("100.00"),
            risk_level=RiskLevel.CRITICAL,
            estimated_loss=Decimal("2400.00"),
        ),
    )

    # Use a separate forecast run for invalid records.
    def make_invalid_prediction(**overrides):
        values = {
            "forecast_run_id": invalid_test_run.id,
        }

        values.update(overrides)

        return make_prediction(**values)

    # Test 4
    expect_failure(
        db,
        "Negative stock quantity",
        make_invalid_prediction(
            stock_quantity=Decimal("-100.000"),
        ),
        "23514",
    )

    # Test 5
    expect_failure(
        db,
        "Negative days until expiry",
        make_invalid_prediction(
            days_until_expiry=-1,
            expected_sales=Decimal("0.000"),
            predicted_wastage_quantity=Decimal("100.000"),
            risk_percentage=Decimal("100.00"),
            risk_level=RiskLevel.CRITICAL,
            estimated_loss=Decimal("2400.00"),
        ),
        "23514",
        "ck_expiry_risk_days_nonnegative",
    )

    # Test 6
    expect_failure(
        db,
        "Negative expected sales",
        make_invalid_prediction(
            expected_sales=Decimal("-10.000"),
        ),
        "23514",
    )

    # Test 7
    expect_failure(
        db,
        "Expected sales exceeding stock",
        make_invalid_prediction(
            expected_sales=Decimal("120.000"),
        ),
        "23514",
    )

    # Test 8
    expect_failure(
        db,
        "Negative predicted wastage",
        make_invalid_prediction(
            predicted_wastage_quantity=Decimal("-10.000"),
        ),
        "23514",
    )

    # Test 9
    expect_failure(
        db,
        "Incorrect predicted wastage calculation",
        make_invalid_prediction(
            predicted_wastage_quantity=Decimal("60.000"),
            risk_percentage=Decimal("60.00"),
            estimated_loss=Decimal("1440.00"),
        ),
        "23514",
        "ck_expiry_risk_wastage_calculation",
    )

    # Test 10
    expect_failure(
        db,
        "Negative risk percentage",
        make_invalid_prediction(
            risk_percentage=Decimal("-10.00"),
        ),
        "23514",
    )

    # Test 11
    expect_failure(
        db,
        "Risk percentage exceeding 100",
        make_invalid_prediction(
            risk_percentage=Decimal("110.00"),
            risk_level=RiskLevel.CRITICAL,
        ),
        "23514",
    )

    # Test 12
    expect_failure(
        db,
        "Incorrect risk percentage calculation",
        make_invalid_prediction(
            risk_percentage=Decimal("60.00"),
        ),
        "23514",
        "ck_expiry_risk_percentage_calculation",
    )

    # Test 13
    expect_failure(
        db,
        "Incorrect risk level classification",
        make_invalid_prediction(
            risk_level=RiskLevel.LOW,
        ),
        "23514",
        "ck_expiry_risk_level_valid",
    )

    # Test 14
    expect_failure(
        db,
        "Expected sales for expired stock",
        make_invalid_prediction(
            days_until_expiry=0,
        ),
        "23514",
        "ck_expiry_risk_expired_sales_valid",
    )

    # Test 15
    expect_failure(
        db,
        "Negative unit cost",
        make_invalid_prediction(
            unit_cost=Decimal("-24.00"),
        ),
        "23514",
    )

    # Test 16
    expect_failure(
        db,
        "Negative estimated loss",
        make_invalid_prediction(
            estimated_loss=Decimal("-1680.00"),
        ),
        "23514",
    )

    # Test 17
    expect_failure(
        db,
        "Incorrect estimated loss calculation",
        make_invalid_prediction(
            estimated_loss=Decimal("1500.00"),
        ),
        "23514",
        "ck_expiry_risk_loss_calculation",
    )

    # Test 18
    expect_failure(
        db,
        "Duplicate expiry risk prediction",
        make_prediction(),
        "23505",
        "uq_expiry_risk_predictions_run_batch",
    )

    # Test 19
    expect_failure(
        db,
        "Cross-organization inventory batch",
        make_invalid_prediction(
            inventory_batch_id=medplus["batch"].id,
        ),
        "23503",
        "fk_expiry_risk_predictions_org_batch",
    )

    # Test 20
    expect_failure(
        db,
        "Cross-organization forecast run",
        make_invalid_prediction(
            forecast_run_id=medplus_run.id,
        ),
        "23503",
        "fk_expiry_risk_predictions_org_run",
    )

    # Test 21
    expect_failure(
        db,
        "Nonexistent inventory batch",
        make_invalid_prediction(
            inventory_batch_id=uuid4(),
        ),
        "23503",
        "fk_expiry_risk_predictions_org_batch",
    )

    # Supporting prediction for organization B.
    medplus_prediction = make_prediction(
        organization_id=medplus["organization"].id,
        inventory_batch_id=medplus["batch"].id,
        forecast_run_id=medplus_run.id,
        unit_cost=Decimal("75.00"),
        estimated_loss=Decimal("5250.00"),
    )

    db.add(medplus_prediction)
    db.flush()

    # Store predictions for upcoming recommendation tests.
    data["freshmart_prediction"] = freshmart_prediction
    data["medplus_prediction"] = medplus_prediction

    print("ExpiryRiskPrediction tests completed: 21/21")



def test_discount_recommendations(db, data):
    print("\n--- DiscountRecommendation Constraint Tests ---")

    freshmart = data["freshmart"]
    medplus = data["medplus"]

    now = data["now"]
    today = data["today"]

    freshmart_prediction = data["freshmart_prediction"]
    medplus_prediction = data["medplus_prediction"]

    # Create additional predictions to avoid
    # duplicate recommendation violations.
    def create_additional_prediction():
        run = ForecastRun(
            organization_id=freshmart["organization"].id,
            model_name="RandomForestRegressor",
            model_version="1.0.0",
            training_cutoff_date=today - timedelta(days=1),
            status=ForecastRunStatus.COMPLETED,
            started_at=now - timedelta(minutes=10),
            completed_at=now,
        )

        db.add(run)
        db.flush()

        prediction = ExpiryRiskPrediction(
            organization_id=freshmart["organization"].id,
            inventory_batch_id=freshmart["batch"].id,
            forecast_run_id=run.id,
            stock_quantity=Decimal("100.000"),
            days_until_expiry=3,
            expected_sales=Decimal("30.000"),
            predicted_wastage_quantity=Decimal("70.000"),
            risk_percentage=Decimal("70.00"),
            risk_level=RiskLevel.HIGH,
            unit_cost=Decimal("24.00"),
            estimated_loss=Decimal("1680.00"),
            generated_at=now,
        )

        db.add(prediction)
        db.flush()

        return prediction

    approved_prediction = create_additional_prediction()
    rejected_prediction = create_additional_prediction()
    invalid_test_prediction = create_additional_prediction()

    def make_recommendation(**overrides):
        values = {
            "organization_id": freshmart["organization"].id,
            "inventory_batch_id": freshmart["batch"].id,
            "expiry_risk_prediction_id": freshmart_prediction.id,
            "original_price": Decimal("30.00"),
            "recommended_price": Decimal("25.50"),
            "unit_cost": Decimal("24.00"),
            "discount_percentage": Decimal("15.00"),
            "reason": "High expiry risk of 70 percent",
            "status": RecommendationStatus.PENDING,
            "reviewed_by": None,
            "reviewed_at": None,
            "valid_until": now + timedelta(days=2),
            "generated_at": now,
        }

        values.update(overrides)

        return DiscountRecommendation(**values)

    # Test 1
    recommendation = expect_success(
        db,
        "Valid pending discount recommendation",
        make_recommendation(),
    )

    # Test 2
    expect_success(
        db,
        "Valid approved discount recommendation",
        make_recommendation(
            expiry_risk_prediction_id=approved_prediction.id,
            status=RecommendationStatus.APPROVED,
            reviewed_by=freshmart["manager"].id,
            reviewed_at=now + timedelta(minutes=10),
        ),
    )

    # Test 3
    expect_success(
        db,
        "Valid rejected discount recommendation",
        make_recommendation(
            expiry_risk_prediction_id=rejected_prediction.id,
            status=RecommendationStatus.REJECTED,
            reviewed_by=freshmart["manager"].id,
            reviewed_at=now + timedelta(minutes=15),
        ),
    )

    def make_invalid_recommendation(**overrides):
        values = {
            "expiry_risk_prediction_id": invalid_test_prediction.id,
        }

        values.update(overrides)

        return make_recommendation(**values)

    # Test 4
    expect_failure(
        db,
        "Zero original price",
        make_invalid_recommendation(
            original_price=Decimal("0.00"),
            recommended_price=Decimal("0.00"),
        ),
        "23514",
        "ck_discount_rec_original_positive",
    )

    # Test 5
    expect_failure(
        db,
        "Negative original price",
        make_invalid_recommendation(
            original_price=Decimal("-30.00"),
        ),
        "23514",
    )

    # Test 6
    expect_failure(
        db,
        "Negative recommended price",
        make_invalid_recommendation(
            recommended_price=Decimal("-25.50"),
        ),
        "23514",
    )

    # Test 7
    expect_failure(
        db,
        "Negative unit cost",
        make_invalid_recommendation(
            unit_cost=Decimal("-24.00"),
        ),
        "23514",
        "ck_discount_rec_cost_nonnegative",
    )

    # Test 8
    expect_failure(
        db,
        "Recommended price exceeds original price",
        make_invalid_recommendation(
            recommended_price=Decimal("35.00"),
        ),
        "23514",
    )

    # Test 9
    expect_failure(
        db,
        "Zero discount percentage",
        make_invalid_recommendation(
            discount_percentage=Decimal("0.00"),
            recommended_price=Decimal("30.00"),
        ),
        "23514",
        "ck_discount_rec_percentage_range",
    )

    # Test 10
    expect_failure(
        db,
        "Negative discount percentage",
        make_invalid_recommendation(
            discount_percentage=Decimal("-10.00"),
        ),
        "23514",
    )

    # Test 11
    expect_failure(
        db,
        "Discount percentage exceeds 100",
        make_invalid_recommendation(
            discount_percentage=Decimal("110.00"),
        ),
        "23514",
    )

    # Test 12
    expect_failure(
        db,
        "Incorrect recommended price calculation",
        make_invalid_recommendation(
            recommended_price=Decimal("26.00"),
        ),
        "23514",
        "ck_discount_rec_price_calculation",
    )

    # Test 13
    expect_failure(
        db,
        "Approved recommendation without review details",
        make_invalid_recommendation(
            status=RecommendationStatus.APPROVED,
        ),
        "23514",
        "ck_discount_rec_review_valid",
    )

    # Test 14
    expect_failure(
        db,
        "Rejected recommendation without review details",
        make_invalid_recommendation(
            status=RecommendationStatus.REJECTED,
        ),
        "23514",
        "ck_discount_rec_review_valid",
    )

    # Test 15
    expect_failure(
        db,
        "Applied recommendation without review details",
        make_invalid_recommendation(
            status=RecommendationStatus.APPLIED,
        ),
        "23514",
        "ck_discount_rec_review_valid",
    )

    # Test 16
    expect_failure(
        db,
        "Reviewer without review timestamp",
        make_invalid_recommendation(
            reviewed_by=freshmart["manager"].id,
        ),
        "23514",
        "ck_discount_rec_review_complete",
    )

    # Test 17
    expect_failure(
        db,
        "Review timestamp without reviewer",
        make_invalid_recommendation(
            reviewed_at=now + timedelta(minutes=10),
        ),
        "23514",
        "ck_discount_rec_review_complete",
    )

    # Test 18
    expect_failure(
        db,
        "Invalid recommendation validity period",
        make_invalid_recommendation(
            valid_until=now,
        ),
        "23514",
        "ck_discount_rec_validity",
    )

    # Test 19
    expect_failure(
        db,
        "Review before recommendation generation",
        make_invalid_recommendation(
            status=RecommendationStatus.APPROVED,
            reviewed_by=freshmart["manager"].id,
            reviewed_at=now - timedelta(minutes=10),
        ),
        "23514",
        "ck_discount_rec_review_time_valid",
    )

    # Test 20
    expect_failure(
        db,
        "Review after recommendation expiration",
        make_invalid_recommendation(
            status=RecommendationStatus.APPROVED,
            reviewed_by=freshmart["manager"].id,
            reviewed_at=now + timedelta(days=3),
        ),
        "23514",
        "ck_discount_rec_review_time_valid",
    )

    # Test 21
    expect_failure(
        db,
        "Duplicate discount recommendation",
        make_recommendation(),
        "23505",
        "uq_discount_recommendations_org_prediction",
    )

    # Test 22
    expect_failure(
        db,
        "Cross-organization discount inventory batch",
        make_invalid_recommendation(
            inventory_batch_id=medplus["batch"].id,
        ),
        "23503",
        "fk_discount_recommendations_org_batch",
    )

    # Test 23
    expect_failure(
        db,
        "Cross-organization expiry risk prediction",
        make_invalid_recommendation(
            expiry_risk_prediction_id=medplus_prediction.id,
        ),
        "23503",
        "fk_discount_recommendations_org_prediction",
    )

    # Test 24
    expect_failure(
        db,
        "Cross-organization discount reviewer",
        make_invalid_recommendation(
            status=RecommendationStatus.APPROVED,
            reviewed_by=medplus["manager"].id,
            reviewed_at=now + timedelta(minutes=10),
        ),
        "23503",
        "fk_discount_recommendations_org_reviewer",
    )

    # Test 25
    expect_failure(
        db,
        "Nonexistent expiry risk prediction",
        make_invalid_recommendation(
            expiry_risk_prediction_id=uuid4(),
        ),
        "23503",
        "fk_discount_recommendations_org_prediction",
    )

    data["freshmart_discount_recommendation"] = recommendation

    print("DiscountRecommendation tests completed: 25/25")




def test_purchase_recommendations(db, data):
    print("\n--- PurchaseRecommendation Constraint Tests ---")

    freshmart = data["freshmart"]
    medplus = data["medplus"]

    now = data["now"]
    today = data["today"]

    freshmart_run = data["freshmart_run"]
    medplus_run = data["medplus_run"]

    def make_recommendation(**overrides):
        values = {
            "organization_id": freshmart["organization"].id,
            "branch_id": freshmart["source_branch"].id,
            "product_id": freshmart["product"].id,
            "supplier_id": freshmart["supplier"].id,
            "forecast_run_id": freshmart_run.id,
            "forecast_start_date": today + timedelta(days=1),
            "forecast_end_date": today + timedelta(days=7),
            "predicted_demand": Decimal("100.000"),
            "usable_stock": Decimal("30.000"),
            "incoming_stock": Decimal("10.000"),
            "safety_stock": Decimal("20.000"),
            "recommended_quantity": Decimal("80.000"),
            "estimated_unit_cost": Decimal("24.00"),
            "estimated_total_cost": Decimal("1920.00"),
            "reason": "Insufficient stock for predicted demand",
            "status": RecommendationStatus.PENDING,
            "reviewed_by": None,
            "reviewed_at": None,
            "valid_until": now + timedelta(days=2),
            "generated_at": now,
        }

        values.update(overrides)

        return PurchaseRecommendation(**values)

    # Test 1
    recommendation = expect_success(
        db,
        "Valid pending purchase recommendation",
        make_recommendation(),
    )

    # Test 2
    expect_success(
        db,
        "Valid approved purchase recommendation",
        make_recommendation(
            forecast_start_date=today + timedelta(days=8),
            forecast_end_date=today + timedelta(days=14),
            status=RecommendationStatus.APPROVED,
            reviewed_by=freshmart["manager"].id,
            reviewed_at=now + timedelta(minutes=10),
        ),
    )

    # Test 3
    expect_success(
        db,
        "Valid applied purchase recommendation",
        make_recommendation(
            forecast_start_date=today + timedelta(days=15),
            forecast_end_date=today + timedelta(days=21),
            status=RecommendationStatus.APPLIED,
            reviewed_by=freshmart["manager"].id,
            reviewed_at=now + timedelta(minutes=15),
        ),
    )

    # Test 4
    expect_success(
        db,
        "Pending purchase recommendation without supplier",
        make_recommendation(
            forecast_start_date=today + timedelta(days=22),
            forecast_end_date=today + timedelta(days=28),
            supplier_id=None,
        ),
    )

    # Use an unused forecast period for invalid records.
    def make_invalid_recommendation(**overrides):
        values = {
            "forecast_start_date": today + timedelta(days=29),
            "forecast_end_date": today + timedelta(days=35),
        }

        values.update(overrides)

        return make_recommendation(**values)

    # Test 5
    expect_failure(
        db,
        "Forecast end date before start date",
        make_invalid_recommendation(
            forecast_end_date=today + timedelta(days=28),
        ),
        "23514",
    )

    # Test 6
    expect_failure(
        db,
        "Negative predicted demand",
        make_invalid_recommendation(
            predicted_demand=Decimal("-100.000"),
        ),
        "23514",
    )

    # Test 7
    expect_failure(
        db,
        "Negative usable stock",
        make_invalid_recommendation(
            usable_stock=Decimal("-30.000"),
        ),
        "23514",
    )

    # Test 8
    expect_failure(
        db,
        "Negative incoming stock",
        make_invalid_recommendation(
            incoming_stock=Decimal("-10.000"),
        ),
        "23514",
    )

    # Test 9
    expect_failure(
        db,
        "Negative safety stock",
        make_invalid_recommendation(
            safety_stock=Decimal("-20.000"),
        ),
        "23514",
    )

    # Test 10
    expect_failure(
        db,
        "Zero recommended purchase quantity",
        make_invalid_recommendation(
            recommended_quantity=Decimal("0.000"),
            estimated_total_cost=Decimal("0.00"),
        ),
        "23514",
    )

    # Test 11
    expect_failure(
        db,
        "Negative recommended purchase quantity",
        make_invalid_recommendation(
            recommended_quantity=Decimal("-80.000"),
        ),
        "23514",
    )

    # Test 12
    expect_failure(
        db,
        "Negative estimated unit cost",
        make_invalid_recommendation(
            estimated_unit_cost=Decimal("-24.00"),
        ),
        "23514",
    )

    # Test 13
    expect_failure(
        db,
        "Negative estimated total cost",
        make_invalid_recommendation(
            estimated_total_cost=Decimal("-1920.00"),
        ),
        "23514",
    )

    # Test 14
    expect_failure(
        db,
        "Incorrect estimated total cost calculation",
        make_invalid_recommendation(
            estimated_total_cost=Decimal("1500.00"),
        ),
        "23514",
    )

    # Test 15
    expect_failure(
        db,
        "Approved purchase recommendation without review details",
        make_invalid_recommendation(
            status=RecommendationStatus.APPROVED,
        ),
        "23514",
    )

    # Test 16
    expect_failure(
        db,
        "Rejected purchase recommendation without review details",
        make_invalid_recommendation(
            status=RecommendationStatus.REJECTED,
        ),
        "23514",
    )

    # Test 17
    expect_failure(
        db,
        "Applied purchase recommendation without review details",
        make_invalid_recommendation(
            status=RecommendationStatus.APPLIED,
        ),
        "23514",
    )

    # Test 18
    expect_failure(
        db,
        "Purchase reviewer without review timestamp",
        make_invalid_recommendation(
            reviewed_by=freshmart["manager"].id,
        ),
        "23514",
    )

    # Test 19
    expect_failure(
        db,
        "Purchase review timestamp without reviewer",
        make_invalid_recommendation(
            reviewed_at=now + timedelta(minutes=10),
        ),
        "23514",
    )

    # Test 20
    expect_failure(
        db,
        "Invalid purchase recommendation validity period",
        make_invalid_recommendation(
            valid_until=now,
        ),
        "23514",
    )

    # Test 21
    expect_failure(
        db,
        "Purchase review before recommendation generation",
        make_invalid_recommendation(
            status=RecommendationStatus.APPROVED,
            reviewed_by=freshmart["manager"].id,
            reviewed_at=now - timedelta(minutes=10),
        ),
        "23514",
    )

    # Test 22
    expect_failure(
        db,
        "Purchase review after recommendation expiration",
        make_invalid_recommendation(
            status=RecommendationStatus.APPROVED,
            reviewed_by=freshmart["manager"].id,
            reviewed_at=now + timedelta(days=3),
        ),
        "23514",
    )

    # Test 23
    expect_failure(
        db,
        "Applied purchase recommendation without supplier",
        make_invalid_recommendation(
            status=RecommendationStatus.APPLIED,
            supplier_id=None,
            reviewed_by=freshmart["manager"].id,
            reviewed_at=now + timedelta(minutes=10),
        ),
        "23514",
    )

    # Test 24
    expect_failure(
        db,
        "Duplicate purchase recommendation",
        make_recommendation(),
        "23505",
        "uq_purchase_rec_run_branch_product_period",
    )

    # Test 25
    expect_failure(
        db,
        "Cross-organization purchase branch",
        make_invalid_recommendation(
            branch_id=medplus["source_branch"].id,
        ),
        "23503",
        "fk_purchase_rec_org_branch",
    )

    # Test 26
    expect_failure(
        db,
        "Cross-organization purchase product",
        make_invalid_recommendation(
            product_id=medplus["product"].id,
        ),
        "23503",
        "fk_purchase_rec_org_product",
    )

    # Test 27
    expect_failure(
        db,
        "Cross-organization purchase supplier",
        make_invalid_recommendation(
            supplier_id=medplus["supplier"].id,
        ),
        "23503",
        "fk_purchase_rec_org_supplier",
    )

    # Test 28
    expect_failure(
        db,
        "Cross-organization purchase forecast run",
        make_invalid_recommendation(
            forecast_run_id=medplus_run.id,
        ),
        "23503",
        "fk_purchase_rec_org_run",
    )

    # Test 29
    expect_failure(
        db,
        "Cross-organization purchase reviewer",
        make_invalid_recommendation(
            status=RecommendationStatus.APPROVED,
            reviewed_by=medplus["manager"].id,
            reviewed_at=now + timedelta(minutes=10),
        ),
        "23503",
        "fk_purchase_rec_org_reviewer",
    )

    # Test 30
    expect_failure(
        db,
        "Nonexistent purchase supplier",
        make_invalid_recommendation(
            supplier_id=uuid4(),
        ),
        "23503",
        "fk_purchase_rec_org_supplier",
    )

    data["freshmart_purchase_recommendation"] = recommendation

    print("PurchaseRecommendation tests completed: 30/30")



def test_stock_transfer_recommendations(db, data):
    print("\n--- StockTransferRecommendation Constraint Tests ---")

    freshmart = data["freshmart"]
    medplus = data["medplus"]

    now = data["now"]
    today = data["today"]

    freshmart_prediction = data["freshmart_prediction"]
    medplus_prediction = data["medplus_prediction"]

    # Create additional predictions to avoid
    # duplicate recommendation violations.
    def create_additional_prediction():
        run = ForecastRun(
            organization_id=freshmart["organization"].id,
            model_name="RandomForestRegressor",
            model_version="1.0.0",
            training_cutoff_date=today - timedelta(days=1),
            status=ForecastRunStatus.COMPLETED,
            started_at=now - timedelta(minutes=10),
            completed_at=now,
        )

        db.add(run)
        db.flush()

        prediction = ExpiryRiskPrediction(
            organization_id=freshmart["organization"].id,
            inventory_batch_id=freshmart["batch"].id,
            forecast_run_id=run.id,
            stock_quantity=Decimal("100.000"),
            days_until_expiry=3,
            expected_sales=Decimal("30.000"),
            predicted_wastage_quantity=Decimal("70.000"),
            risk_percentage=Decimal("70.00"),
            risk_level=RiskLevel.HIGH,
            unit_cost=Decimal("24.00"),
            estimated_loss=Decimal("1680.00"),
            generated_at=now,
        )

        db.add(prediction)
        db.flush()

        return prediction

    approved_prediction = create_additional_prediction()
    rejected_prediction = create_additional_prediction()
    applied_prediction = create_additional_prediction()
    invalid_test_prediction = create_additional_prediction()

    def make_recommendation(**overrides):
        values = {
            "organization_id": freshmart["organization"].id,
            "expiry_risk_prediction_id": freshmart_prediction.id,
            "source_batch_id": freshmart["batch"].id,
            "destination_branch_id": freshmart["destination_branch"].id,
            "recommended_quantity": Decimal("55.000"),
            "estimated_transport_cost": Decimal("200.00"),
            "estimated_loss_avoided": Decimal("1320.00"),
            "expected_arrival_at": now + timedelta(days=1),
            "reason": "Transfer excess stock to a high-demand branch",
            "status": RecommendationStatus.PENDING,
            "reviewed_by": None,
            "reviewed_at": None,
            "stock_transfer_id": None,
            "valid_until": now + timedelta(days=2),
            "generated_at": now,
        }

        values.update(overrides)

        return StockTransferRecommendation(**values)

    # Test 1
    recommendation = expect_success(
        db,
        "Valid pending stock transfer recommendation",
        make_recommendation(),
    )

    # Test 2
    expect_success(
        db,
        "Valid approved stock transfer recommendation",
        make_recommendation(
            expiry_risk_prediction_id=approved_prediction.id,
            status=RecommendationStatus.APPROVED,
            reviewed_by=freshmart["manager"].id,
            reviewed_at=now + timedelta(minutes=10),
        ),
    )

    # Test 3
    expect_success(
        db,
        "Valid rejected stock transfer recommendation",
        make_recommendation(
            expiry_risk_prediction_id=rejected_prediction.id,
            status=RecommendationStatus.REJECTED,
            reviewed_by=freshmart["manager"].id,
            reviewed_at=now + timedelta(minutes=15),
        ),
    )

    # Test 4
    expect_success(
        db,
        "Valid applied stock transfer recommendation",
        make_recommendation(
            expiry_risk_prediction_id=applied_prediction.id,
            status=RecommendationStatus.APPLIED,
            reviewed_by=freshmart["manager"].id,
            reviewed_at=now + timedelta(minutes=20),
            stock_transfer_id=freshmart["transfer"].id,
        ),
    )

    def make_invalid_recommendation(**overrides):
        values = {
            "expiry_risk_prediction_id": invalid_test_prediction.id,
        }

        values.update(overrides)

        return make_recommendation(**values)

    # Test 5
    expect_failure(
        db,
        "Zero recommended transfer quantity",
        make_invalid_recommendation(
            recommended_quantity=Decimal("0.000"),
        ),
        "23514",
        "ck_stock_transfer_rec_quantity_positive",
    )

    # Test 6
    expect_failure(
        db,
        "Negative recommended transfer quantity",
        make_invalid_recommendation(
            recommended_quantity=Decimal("-55.000"),
        ),
        "23514",
        "ck_stock_transfer_rec_quantity_positive",
    )

    # Test 7
    expect_failure(
        db,
        "Negative estimated transportation cost",
        make_invalid_recommendation(
            estimated_transport_cost=Decimal("-200.00"),
        ),
        "23514",
        "ck_stock_transfer_rec_transport_nonnegative",
    )

    # Test 8
    expect_failure(
        db,
        "Negative estimated loss avoided",
        make_invalid_recommendation(
            estimated_loss_avoided=Decimal("-1320.00"),
        ),
        "23514",
        "ck_stock_transfer_rec_loss_nonnegative",
    )

    # Test 9
    expect_failure(
        db,
        "Expected arrival before recommendation generation",
        make_invalid_recommendation(
            expected_arrival_at=now - timedelta(days=1),
        ),
        "23514",
        "ck_stock_transfer_rec_arrival_valid",
    )

    # Test 10
    expect_failure(
        db,
        "Approved transfer recommendation without review details",
        make_invalid_recommendation(
            status=RecommendationStatus.APPROVED,
        ),
        "23514",
        "ck_stock_transfer_rec_review_valid",
    )

    # Test 11
    expect_failure(
        db,
        "Rejected transfer recommendation without review details",
        make_invalid_recommendation(
            status=RecommendationStatus.REJECTED,
        ),
        "23514",
        "ck_stock_transfer_rec_review_valid",
    )

    # Test 12
    expect_failure(
        db,
        "Applied transfer recommendation without review details",
        make_invalid_recommendation(
            status=RecommendationStatus.APPLIED,
            stock_transfer_id=freshmart["transfer"].id,
        ),
        "23514",
        "ck_stock_transfer_rec_review_valid",
    )

    # Test 13
    expect_failure(
        db,
        "Transfer reviewer without review timestamp",
        make_invalid_recommendation(
            reviewed_by=freshmart["manager"].id,
        ),
        "23514",
        "ck_stock_transfer_rec_review_complete",
    )

    # Test 14
    expect_failure(
        db,
        "Transfer review timestamp without reviewer",
        make_invalid_recommendation(
            reviewed_at=now + timedelta(minutes=10),
        ),
        "23514",
        "ck_stock_transfer_rec_review_complete",
    )

    # Test 15
    expect_failure(
        db,
        "Invalid transfer recommendation validity period",
        make_invalid_recommendation(
            valid_until=now,
        ),
        "23514",
        "ck_stock_transfer_rec_validity",
    )

    # Test 16
    expect_failure(
        db,
        "Transfer review before recommendation generation",
        make_invalid_recommendation(
            status=RecommendationStatus.APPROVED,
            reviewed_by=freshmart["manager"].id,
            reviewed_at=now - timedelta(minutes=10),
        ),
        "23514",
        "ck_stock_transfer_rec_review_time",
    )

    # Test 17
    expect_failure(
        db,
        "Transfer review after recommendation expiration",
        make_invalid_recommendation(
            status=RecommendationStatus.APPROVED,
            reviewed_by=freshmart["manager"].id,
            reviewed_at=now + timedelta(days=3),
        ),
        "23514",
        "ck_stock_transfer_rec_review_time",
    )

    # Test 18
    expect_failure(
        db,
        "Applied recommendation without actual stock transfer",
        make_invalid_recommendation(
            status=RecommendationStatus.APPLIED,
            reviewed_by=freshmart["manager"].id,
            reviewed_at=now + timedelta(minutes=10),
            stock_transfer_id=None,
        ),
        "23514",
        "ck_stock_transfer_rec_applied_transfer",
    )

    # Test 19
    expect_failure(
        db,
        "Pending recommendation with actual stock transfer",
        make_invalid_recommendation(
            stock_transfer_id=freshmart["transfer"].id,
        ),
        "23514",
        "ck_stock_transfer_rec_applied_transfer",
    )

    # Test 20
    expect_failure(
        db,
        "Duplicate stock transfer recommendation",
        make_recommendation(),
        "23505",
        "uq_stock_transfer_rec_prediction_destination",
    )

    # Test 21
    expect_failure(
        db,
        "Cross-organization transfer expiry prediction",
        make_invalid_recommendation(
            expiry_risk_prediction_id=medplus_prediction.id,
        ),
        "23503",
        "fk_stock_transfer_rec_org_prediction",
    )

    # Test 22
    expect_failure(
        db,
        "Cross-organization transfer source batch",
        make_invalid_recommendation(
            source_batch_id=medplus["batch"].id,
        ),
        "23503",
        "fk_stock_transfer_rec_org_batch",
    )

    # Test 23
    expect_failure(
        db,
        "Cross-organization transfer destination branch",
        make_invalid_recommendation(
            destination_branch_id=medplus["destination_branch"].id,
        ),
        "23503",
        "fk_stock_transfer_rec_org_destination",
    )

    # Test 24
    expect_failure(
        db,
        "Cross-organization transfer reviewer",
        make_invalid_recommendation(
            status=RecommendationStatus.APPROVED,
            reviewed_by=medplus["manager"].id,
            reviewed_at=now + timedelta(minutes=10),
        ),
        "23503",
        "fk_stock_transfer_rec_org_reviewer",
    )

    # Test 25
    expect_failure(
        db,
        "Cross-organization actual stock transfer",
        make_invalid_recommendation(
            status=RecommendationStatus.APPLIED,
            reviewed_by=freshmart["manager"].id,
            reviewed_at=now + timedelta(minutes=10),
            stock_transfer_id=medplus["transfer"].id,
        ),
        "23503",
        "fk_stock_transfer_rec_org_transfer",
    )

    # Test 26
    expect_failure(
        db,
        "Nonexistent actual stock transfer",
        make_invalid_recommendation(
            status=RecommendationStatus.APPLIED,
            reviewed_by=freshmart["manager"].id,
            reviewed_at=now + timedelta(minutes=10),
            stock_transfer_id=uuid4(),
        ),
        "23503",
        "fk_stock_transfer_rec_org_transfer",
    )

    data["freshmart_transfer_recommendation"] = recommendation

    print("StockTransferRecommendation tests completed: 26/26")



def main():
    db = SessionLocal()

    try:
        print("=" * 65)
        print("StockSense AI - AI Database Constraint Testing")
        print("=" * 65)

        # Create temporary supporting records
        data = create_test_data(db)

        # Execute all six AI model test groups
        test_forecast_runs(db, data)

        test_demand_forecasts(db, data)

        test_expiry_risk_predictions(db, data)

        test_discount_recommendations(db, data)

        test_purchase_recommendations(db, data)

        test_stock_transfer_recommendations(db, data)

        print("\n" + "=" * 65)
        print("ALL AI DATABASE CONSTRAINT TESTS PASSED")
        print("=" * 65)

        print("ForecastRun:                 11/11")
        print("DemandForecast:              15/15")
        print("ExpiryRiskPrediction:        21/21")
        print("DiscountRecommendation:      25/25")
        print("PurchaseRecommendation:      30/30")
        print("StockTransferRecommendation: 26/26")

        print("-" * 65)
        print("Total tests passed: 128/128")
        print("=" * 65)

    except Exception as error:
        print(f"\nTEST EXECUTION FAILED: {error}")
        raise

    finally:
        db.rollback()
        db.close()

        print("\nTest transaction rolled back.")
        print("Database session closed.")


if __name__ == "__main__":
    main()
