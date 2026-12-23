# StockSense AI – Product Expiry and Demand Intelligence System

## Overview

StockSense AI is an AI-powered inventory management and demand intelligence platform designed to help supermarkets, grocery stores, pharmacies, and retail businesses reduce product wastage, optimize inventory levels, and improve operational efficiency.

The platform combines inventory management, machine learning-based demand forecasting, expiry risk prediction, and intelligent recommendations to support data-driven business decisions.

## Objectives

- Reduce product expiry and inventory wastage.
- Predict future product demand using historical sales data.
- Identify products at risk of expiring before being sold.
- Recommend optimal discounts for near-expiry products.
- Optimize inventory distribution across multiple branches.
- Improve purchasing decisions and minimize financial losses.

## Planned Features

- **Multi-Tenant Architecture:** Support multiple organizations with isolated business data.
- **Authentication and Authorization:** Secure JWT-based authentication and role-based access control.
- **Branch Management:** Manage multiple branches within an organization.
- **Supplier Management:** Maintain supplier information and product sourcing details.
- **Product Management:** Manage product information and categories.
- **Batch-Level Inventory Tracking:** Track stock quantities, manufacturing dates, and expiry dates.
- **Sales Management:** Record and analyze product sales.
- **Demand Forecasting:** Predict future product demand using machine learning.
- **Expiry Risk Prediction:** Identify inventory at risk of expiring before being sold.
- **Smart Discount Recommendations:** Recommend discounts to reduce potential wastage.
- **Stock Transfer Recommendations:** Suggest inventory transfers between branches based on demand and stock availability.
- **Purchase Recommendations:** Recommend suitable purchase quantities based on predicted demand.
- **Wastage and Financial Loss Analysis:** Monitor inventory wastage and associated financial losses.
- **Interactive Analytics Dashboard:** Visualize inventory, sales, predictions, and business insights.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming Languages | Python, JavaScript |
| Frontend | React.js, HTML, CSS |
| Backend | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database Migrations | Alembic |
| Data Validation | Pydantic |
| Configuration Management | Pydantic Settings |
| Machine Learning | Scikit-learn |
| Data Processing | Pandas, NumPy |
| Authentication | JWT, Argon2 |
| Data Visualization | Recharts |
| Package Management | uv, npm |
| API Testing | Swagger UI, Postman |
| Version Control | Git, GitHub |

## System Architecture

The application follows a modular, layered architecture to ensure maintainability, scalability, and separation of concerns.

```text
React Frontend
       |
FastAPI REST APIs
       |
Service Layer
       |
Repository Layer
       |
SQLAlchemy ORM
       |
PostgreSQL Database
```

Machine learning and recommendation modules will integrate with the backend service layer to provide predictive analytics and intelligent business recommendations.

## Project Structure

```text
StockSense-AI/
├── backend/
│   ├── alembic/
│   ├── src/
│   │   └── backend/
│   │       ├── api/
│   │       ├── core/
│   │       ├── database/
│   │       ├── models/
│   │       ├── schemas/
│   │       ├── repositories/
│   │       ├── services/
│   │       ├── utils/
│   │       └── main.py
│   ├── tests/
│   ├── .env.example
│   ├── alembic.ini
│   ├── pyproject.toml
│   └── uv.lock
├── frontend/
├── ml/
├── docs/
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.12 or compatible version
- PostgreSQL
- uv package manager
- Git

### Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Install project dependencies:

```bash
uv sync
```

Create a PostgreSQL database named `stocksense_db`.

Create a `.env` file using `.env.example` as a reference and configure your database credentials.

Start the FastAPI development server:

```bash
uv run uvicorn backend.main:app --reload
```

### API Documentation

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

### Available Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Application welcome message |
| GET | /health | Application health status |

## Security

- Environment-based configuration management.
- Database credentials excluded from version control.
- JWT-based authentication and secure password hashing planned.
- Organization-level data isolation and role-based authorization planned.

## Development Status

The project is currently under active development.

- [x] Requirements analysis and architecture planning
- [x] Initial project structure
- [x] FastAPI backend initialization
- [x] PostgreSQL database configuration
- [x] SQLAlchemy engine and session configuration
- [x] Environment variable management
- [x] Database dependency injection
- [x] Database connectivity testing
- [x] Alembic migration configuration
- [ ] Database schema design
- [ ] Authentication and authorization
- [ ] Branch and supplier management
- [ ] Product and inventory management
- [ ] Sales management
- [ ] Machine learning demand forecasting
- [ ] Expiry risk prediction
- [ ] Intelligent recommendation modules
- [ ] Wastage and financial loss analysis
- [ ] Frontend development
- [ ] Integration and testing
- [ ] Cloud deployment

## Author

**Anjali Chintanaboina**