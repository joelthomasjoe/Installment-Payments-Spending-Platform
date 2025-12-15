# Installment Payments & Spending Platform

A full-stack web application that simulates installment-based payments (BNPL-style). Users can create purchases, split them into installments, track payment status, and view spending analytics.

## Architecture Overview

```
┌─────────────────┐
│   React + TS    │  Frontend (Port 3000)
│   Apollo Client │
└────────┬────────┘
         │ GraphQL
         │
┌────────▼────────┐
│   FastAPI       │  Backend (Port 8000)
│   Strawberry    │
│   GraphQL       │
└────────┬────────┘
         │ SQLAlchemy
         │
┌────────▼────────┐
│  PostgreSQL     │  Database (Port 5432)
└─────────────────┘
```

## Tech Stack

### Frontend
- **React 18** with **TypeScript**
- **Apollo Client** for GraphQL queries and mutations
- **React Router** for navigation
- **Tailwind CSS** for styling

### Backend
- **FastAPI** - Modern Python web framework
- **Strawberry GraphQL** - GraphQL implementation
- **SQLAlchemy** - ORM for database operations
- **Alembic** - Database migrations
- **Pydantic** - Data validation

### Database
- **PostgreSQL** - Relational database

### DevOps
- **Docker** & **docker-compose** - Containerization
- **GitHub Actions** - CI/CD pipeline
- **Pytest** - Backend testing

## Project Structure

```
.
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI application entry point
│   │   ├── database.py          # Database connection and session management
│   │   ├── models.py             # SQLAlchemy models (User, Purchase, Installment, Payment)
│   │   ├── schemas.py            # Pydantic schemas for validation
│   │   ├── graphql/
│   │   │   ├── __init__.py
│   │   │   ├── schema.py         # GraphQL schema definition
│   │   │   ├── queries.py        # GraphQL queries
│   │   │   ├── mutations.py      # GraphQL mutations
│   │   │   └── types.py          # GraphQL type definitions
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── purchase_service.py    # Purchase business logic
│   │   │   ├── installment_service.py # Installment calculation logic
│   │   │   ├── payment_service.py     # Payment processing and state management
│   │   │   └── retry_service.py       # Failed payment retry logic
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── idempotency.py    # Idempotency key management
│   │       └── errors.py         # Custom error classes
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── test_installments.py
│   │   ├── test_payments.py
│   │   └── test_idempotency.py
│   ├── alembic/                  # Database migrations
│   ├── Dockerfile
│   ├── requirements.txt
│   └── pytest.ini
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Dashboard.tsx
│   │   │   ├── PurchaseForm.tsx
│   │   │   ├── PaymentHistory.tsx
│   │   │   └── common/
│   │   ├── pages/
│   │   │   ├── DashboardPage.tsx
│   │   │   ├── CreatePurchasePage.tsx
│   │   │   └── PaymentHistoryPage.tsx
│   │   ├── graphql/
│   │   │   ├── queries.ts
│   │   │   └── mutations.ts
│   │   ├── hooks/
│   │   │   └── useGraphQL.ts
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── Dockerfile
│   ├── package.json
│   └── tsconfig.json
├── docker-compose.yml
├── .github/
│   └── workflows/
│       └── ci.yml
└── .gitignore
```

## Setup Instructions

### Prerequisites
- Docker and Docker Compose installed
- Git

### Quick Start

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd "Installment Payments & Spending Platform"
   ```

2. **Set up environment variables**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and set secure passwords. The `.env` file is gitignored and will not be committed.

3. **Start all services**
   ```bash
   docker-compose up --build
   ```

3. **Run database migrations**
   ```bash
   docker-compose exec backend alembic upgrade head
   ```

4. **Seed initial data (optional)**
   ```bash
   docker-compose exec backend python scripts/seed_data.py
   ```
   This creates a test user (ID: 1) with sample purchases.

5. **Access the application**
   - Frontend: http://localhost:3000
   - Backend GraphQL Playground: http://localhost:8000/graphql
   - Backend API Docs: http://localhost:8000/docs

### Development Setup

#### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

#### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Running Tests

#### Backend Tests
```bash
cd backend
pytest
```

#### Frontend Tests
```bash
cd frontend
npm test
```

## API Examples

### GraphQL Queries

#### Get User Dashboard Data
```graphql
query GetDashboard {
  dashboard {
    totalPurchases
    totalSpent
    upcomingPayments {
      id
      amount
      dueDate
      status
      purchase {
        description
      }
    }
    recentPurchases {
      id
      description
      totalAmount
      installmentCount
      createdAt
    }
  }
}
```

#### Get Payment History
```graphql
query GetPaymentHistory {
  payments {
    id
    amount
    status
    createdAt
    installment {
      id
      purchase {
        description
      }
    }
  }
}
```

### GraphQL Mutations

#### Create Purchase
```graphql
mutation CreatePurchase($input: CreatePurchaseInput!) {
  createPurchase(input: $input) {
    purchase {
      id
      description
      totalAmount
      installmentCount
      installments {
        id
        amount
        dueDate
        status
      }
    }
  }
}
```

Variables:
```json
{
  "input": {
    "description": "Laptop",
    "totalAmount": 1200.00,
    "installmentCount": 6,
    "userId": 1
  }
}
```

#### Process Payment
```graphql
mutation ProcessPayment($input: ProcessPaymentInput!) {
  processPayment(input: $input) {
    payment {
      id
      amount
      status
      installment {
        id
        status
      }
    }
  }
}
```

Variables:
```json
{
  "input": {
    "installmentId": 1,
    "amount": 200.00,
    "idempotencyKey": "unique-key-123"
  }
}
```

## Design Tradeoffs

### Payment State Management
- **Strict State Transitions**: Enforced at the database level using CHECK constraints and application logic
- **Idempotency**: Uses idempotency keys stored in the database to prevent duplicate payments
- **Tradeoff**: Additional database queries for idempotency checks, but ensures data integrity

### Installment Calculation
- **Equal Installments**: All installments are equal amounts (total / count)
- **Due Dates**: Calculated based on purchase date + installment number * frequency
- **Tradeoff**: Simple calculation, but doesn't handle edge cases like leap years or variable month lengths

### Retry Logic
- **Automatic Retry**: Failed payments can be automatically retried
- **Manual Override**: Users can manually retry failed payments
- **Tradeoff**: Simple retry mechanism, but doesn't implement exponential backoff (can be added)

### GraphQL vs REST
- **Chosen GraphQL**: Better for frontend flexibility, single endpoint, type safety
- **Tradeoff**: More complex setup, but better developer experience

## Reliability Considerations

### Failure Scenarios & Mitigation

1. **Payment Processing Failures**
   - **Scenario**: External payment gateway fails
   - **Mitigation**: Payment status set to FAILED, retry mechanism available
   - **Monitoring**: Log all payment attempts with status

2. **Database Connection Loss**
   - **Scenario**: PostgreSQL connection drops
   - **Mitigation**: SQLAlchemy connection pooling with retry logic
   - **Monitoring**: Connection pool metrics

3. **Idempotency Key Collision**
   - **Scenario**: Same idempotency key used twice
   - **Mitigation**: Database unique constraint on idempotency keys, return existing payment
   - **Monitoring**: Log idempotency key collisions

4. **Concurrent Payment Processing**
   - **Scenario**: Multiple requests process same installment simultaneously
   - **Mitigation**: Database-level locking, idempotency keys
   - **Monitoring**: Track concurrent payment attempts

5. **Installment Calculation Errors**
   - **Scenario**: Division by zero or invalid installment count
   - **Mitigation**: Input validation, minimum installment count (1)
   - **Monitoring**: Log calculation errors

### Logging Strategy
- **Payment Events**: All payment attempts logged with status, amount, timestamp
- **State Transitions**: Log all state changes for audit trail
- **Errors**: Structured error logging with context
- **Performance**: Log slow queries and API response times

## Database Schema Decisions

### Indexes
- **payments.idempotency_key**: Unique index for idempotency checks
- **installments.due_date**: Index for querying upcoming payments
- **payments.created_at**: Index for payment history queries
- **purchases.user_id**: Index for user-specific queries

### Relationships
- **User → Purchase**: One-to-many (user can have multiple purchases)
- **Purchase → Installment**: One-to-many (purchase split into installments)
- **Installment → Payment**: One-to-many (installment can have multiple payment attempts)

### Constraints
- **Payment Status**: CHECK constraint ensures valid state transitions
- **Installment Amount**: Ensures sum equals purchase total
- **Payment Amount**: Must match installment amount

## License

MIT

