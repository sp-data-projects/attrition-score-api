# Employee Attrition Score API

Production-grade ML scoring API that predicts employee attrition risk. Built for HR dashboards and manager portals with role-based access control.

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌──────────┐
│  HR Dashboard│────▶│  API Gateway │────▶│  Lambda  │──────▶ DynamoDB
│  Manager     │     │  + Cognito   │     │ (FastAPI)│        (scores)
│  Portal      │     └──────────────┘     └──────────┘
└─────────────┘                                │
                                               ▼
┌──────────────┐     ┌──────────────┐     ┌──────────┐
│ EventBridge  │────▶│Step Functions│────▶│  Scorer  │──────▶ S3 (model)
│ (daily 6am) │     │  (pipeline)  │     │  Lambda  │
└──────────────┘     └──────────────┘     └──────────┘
```

**Stack**: FastAPI · XGBoost · AWS Lambda · API Gateway · DynamoDB · S3 · Step Functions · Cognito · CDK (Python)

## API Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/health` | Cognito JWT | Health check |
| GET | `/scores` | HR | Paginated org-wide scores |
| GET | `/scores/{employee_id}` | HR / Manager (own team) | Single employee score |
| GET | `/scores/team/{manager_id}` | HR / Manager (own team) | Team scores |
| POST | `/scores/refresh` | HR | Trigger batch re-scoring |

## Prerequisites

- Python 3.11+
- AWS CLI configured with a named profile
- AWS CDK CLI (`npm install -g aws-cdk`)
- Node.js (for CDK)

## Quick Start

```bash
# Install dependencies
make dev

# Train the model locally
make train

# Build the Lambda dependency layer
python scripts/build_layer.py

# Bootstrap CDK (first time only)
cd cdk && cdk bootstrap && cd ..

# Deploy all stacks
make deploy

# Seed employee data
python scripts/seed_employees.py --table attrition-scores-dev

# Upload trained model to S3 (use BucketName from deploy output)
aws s3 cp model/xgboost_attrition.joblib s3://<BUCKET_NAME>/model/xgboost_attrition.joblib

# Create test users in Cognito (use outputs from deploy)
python scripts/create_test_user.py --pool-id <POOL_ID> --client-id <CLIENT_ID> --password '<YOUR_PASSWORD>'

# Test the API
curl -H "Authorization: Bearer <TOKEN>" <API_URL>/health
```

## Project Structure

```
├── api/                          # FastAPI application
│   ├── main.py                   # App entrypoint + Lambda handler
│   ├── auth.py                   # Cognito JWT auth + RBAC
│   ├── config.py                 # Environment-based settings
│   ├── schemas.py                # Pydantic request/response models
│   ├── routes/
│   │   ├── health.py
│   │   └── scores.py
│   └── services/
│       └── dynamo.py             # DynamoDB data access layer
├── pipeline/                     # Batch scoring pipeline
│   ├── features.py               # Feature engineering
│   └── scorer.py                 # Scoring Lambda handler
├── model/                        # ML model training
│   ├── train.py                  # XGBoost training script
│   ├── MODEL_CARD.md             # Model documentation
│   └── metrics.json              # Training metrics
├── cdk/                          # AWS CDK infrastructure
│   ├── app.py                    # CDK app entrypoint
│   ├── cdk.json
│   └── attrition_score/stacks/
│       ├── storage.py            # DynamoDB + S3
│       ├── auth.py               # Cognito user pool
│       ├── compute.py            # Lambda functions + layer
│       ├── api.py                # API Gateway + Cognito authorizer
│       └── pipeline.py           # Step Functions + EventBridge
├── tests/
├── scripts/
│   ├── build_layer.py            # Build Lambda dependency layer
│   ├── seed_employees.py         # Seed synthetic employee data
│   └── create_test_user.py       # Create Cognito test users
├── pyproject.toml
└── Makefile
```

## Security

- All API endpoints require Cognito JWT authentication
- No public endpoints — health check also requires auth
- S3 bucket blocks all public access
- Cognito self-signup disabled — users created by admin only
- Role-based access: HR sees all scores, managers see only their direct reports
- No credentials or account IDs in source code

## Testing

```bash
make test
```

## DynamoDB Data Model

Single-table design with three GSIs:

| Access Pattern | Key | Index |
|---|---|---|
| Get employee score | `pk=EMP#<id>`, `sk=SCORE#latest` | Table |
| Get team scores | `gsi1pk=MGR#<id>`, `gsi1sk=SCORE#*` | GSI1 |
| List all scores (sorted) | `gsi2pk=SCORES`, `gsi2sk=SCORE#<ts>#<id>` | GSI2 |
| Get department scores | `gsi3pk=DEPT#<name>`, `gsi3sk=SCORE#*` | GSI3 |

## Cost Estimate (dev)

All serverless — pay only for what you use. Idle cost is near $0/mo. Typical dev usage < $5/mo.

## License

MIT
