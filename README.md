# BridgeTheGap

BridgeTheGap is a Flask-based mentorship platform that connects students with retired professionals. It provides role-based profiles, mentor discovery, session booking, verification documents, meeting tools, learning tasks, ratings, and sector news.

## Features

- Student and retiree registration and login
- Wisdom Match quiz during onboarding
- Role-specific verification profiles
- Industry sector filtering and mentor search
- Pending, accepted, denied, and completed mentorship sessions
- Session booking with time-conflict detection
- Meeting workspace with session notes and homework tasks
- Mutual session ratings and rolling review averages
- Mentor, reverse-mentor, and tech-help availability modes
- Sector news and mentor takes
- SQLite-backed users, documents, and sessions

## Technology

- Python 3
- Flask 3
- SQLite 3
- Jinja2 templates
- Bootstrap 5 and Bootstrap Icons
- Boto3 for optional AWS integration
- Gunicorn for production-style process hosting

## Database

The application uses a local SQLite database:

```text
bridgethegap.db
```

It is created and seeded by `init_db.py`. The database is not hosted on AWS and no MySQL or PostgreSQL server is required.

### Tables

| Table | Purpose |
|---|---|
| `users` | Accounts, roles, profiles, ratings, preferences, and learning data |
| `documents` | Verification-vault document metadata |
| `sessions` | Bookings, session status, ratings, homework, and summaries |

### Reinitialize the database

```powershell
python init_db.py
```

Running this command deletes the existing `bridgethegap.db` file and recreates it with demo data.

## AWS Integration

The project contains optional AWS integration hooks for S3, Rekognition, DynamoDB, SNS, and Bedrock. AWS operations are not required for local development.

- S3: document uploads and verification links
- Rekognition: optional document or image analysis
- DynamoDB: optional rating metrics
- SNS: optional session notifications
- Bedrock: optional AI summaries

These features depend on valid AWS credentials and provisioned AWS resources. AWS credentials must not be committed to Git.

## Firebase Firestore

The application uses Firebase Admin and Cloud Firestore for its shared database.

Set `FIREBASE_PROJECT_ID` and `FIREBASE_CREDENTIALS_PATH` in `.env`. The service-account
JSON is stored locally under `.firebase/` and is ignored by Git.

To migrate the seeded SQLite database:

```powershell
python init_db.py
python migrate_sqlite_to_firebase.py
```

## Getting Started

### 1. Clone the repository

```powershell
git clone https://github.com/Atharv2504/BridgeTheGap.git
cd BridgeTheGap
```

### 2. Create a virtual environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Copy the example file:

```powershell
Copy-Item .env.example .env
```

The local application requires no AWS values. If AWS features are needed, add valid credentials and resource names to `.env`:

```env
FLASK_SECRET_KEY=replace-this-with-a-random-secret
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_DEFAULT_REGION=us-east-1
AWS_S3_BUCKET_NAME=
AWS_DYNAMODB_TABLE_NAME=rating-metrics
AWS_SNS_TOPIC_ARN=
```

Prefer temporary credentials or an IAM role on hosted infrastructure. Never commit `.env`.

### 5. Initialize the database

```powershell
python init_db.py
```

### 6. Start the application

```powershell
python app.py
```

Open:

```text
http://127.0.0.1:5000
```

The server listens on all network interfaces and is available on the local network as `http://<host-ip>:5000`.

## Demo Accounts

Demo accounts are inserted by `init_db.py`.

| Role | Email | Password |
|---|---|---|
| Student | `student@example.com` | `password123` |
| Retiree | `sarah@example.com` | `password123` |
| Retiree | `john@example.com` | `password123` |
| Retiree | `alice@example.com` | `password123` |
| Retiree | `robert@example.com` | `password123` |

These accounts are for local demonstration only.

## Main Application Areas

| Area | Description |
|---|---|
| `/` | Landing page |
| `/register` | Student or retiree registration |
| `/login` | Session-based login |
| `/setup_profile` | Verification and profile completion |
| `/profile` | Identity hub and verification vault |
| `/booking` | Sector-filtered mentor directory |
| `/tracker` | Student progress or retiree request dashboard |
| `/news` | Industry-sector news |
| `/masterclass` | Masterclass listing |
| `/meeting/<session_id>` | Session meeting workspace |
| `/rate_session/<session_id>` | Mutual post-session rating |

## Project Structure

```text
BridgeTheGap/
|-- app.py                  # Flask application and routes
|-- init_db.py              # SQLite schema and demo data
|-- boto3_services.py       # Optional AWS service helpers
|-- requirements.txt        # Python dependencies
|-- .env.example            # Safe environment variable template
|-- infra/                  # Single CloudFormation AWS template
|-- static/
|   `-- css/style.css       # Custom styles
`-- templates/
    |-- base.html
    |-- landing.html
    |-- login.html
    |-- register.html
    `-- ...                 # Product and profile templates
```

## AWS Resource Setup

The AWS resources are managed by the single CloudFormation template in `infra/`.

```powershell
aws cloudformation deploy `
  --template-file infra/bridge-the-gap-infrastructure.yaml `
  --stack-name bridgethegap-infrastructure `
  --region us-east-1 `
  --capabilities CAPABILITY_NAMED_IAM `
  --parameter-overrides `
    AwsAccountId=482314592899 `
    S3BucketName=bridgethegap-vault-a6811515 `
    DynamoDBTableName=rating-metrics `
    SnsTopicName=bridgethegap-notifications `
    IamAdminUserName=BridgeTheGapAdmin
```

In the CloudFormation console, open the **Outputs** tab and copy `EnvironmentFileValues` into the project `.env` file. The template creates:

- DynamoDB table: `rating-metrics`
- SNS topic: `bridgethegap-notifications`
- A private, encrypted S3 bucket with a globally unique name beginning with `bridgethegap-vault-`
- IAM administrator user `BridgeTheGapAdmin`
- A Secrets Manager secret containing `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`

## Development Notes

- The app currently stores passwords as plain text. It should not be deployed as-is for public production use.
- Flask's secret key should be replaced with a cryptographically random value.
- SQLite is suitable for local development and small demonstrations, not concurrent production workloads.
- AWS-integrated features may use mock fallbacks or fail gracefully when resources or credentials are unavailable.
- The repository should use HTTPS and IAM roles or temporary credentials in any deployed environment.
- Before production deployment, add password hashing, CSRF protection, authorization checks, file validation, database migration tooling, and structured logging.

## License

No license has been added to this repository. All rights are reserved unless a license is explicitly provided.
