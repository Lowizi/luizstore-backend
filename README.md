# LuizStores Backend API

Django REST API for LuizStores marketplace.

## Tech Stack

- **Django 5** - Web framework
- **Django REST Framework** - API toolkit
- **PostgreSQL** - Database
- **Redis** - Caching, sessions, Celery broker
- **Celery** - Async task queue
- **Cloudinary** - Media storage
- **JWT** - Authentication

## Setup

1. Create virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   venv\Scripts\activate     # Windows
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Copy environment variables:
   ```bash
   cp .env.example .env
   # Edit .env with your values
   ```

4. Run migrations:
   ```bash
   python manage.py migrate
   ```

5. Create superuser (admin):
   ```bash
   python manage.py createsuperuser
   ```

6. Run development server:
   ```bash
   python manage.py runserver
   ```

7. (Optional) Run Celery worker:
   ```bash
   celery -A core worker --loglevel=info
   ```

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/signup/` | Register new user |
| POST | `/api/auth/login/` | Login (get JWT) |
| POST | `/api/auth/logout/` | Logout (blacklist token) |
| POST | `/api/auth/token/refresh/` | Refresh access token |
| POST | `/api/auth/verify-email/` | Verify email with OTP |
| POST | `/api/auth/resend-verification/` | Resend verification OTP |
| GET | `/api/auth/profile/` | Get user profile |
| PUT | `/api/auth/profile/` | Update user profile |
| POST | `/api/auth/change-password/` | Change password |
| GET | `/api/auth/test/` | Test authentication |

## User Roles

- **buyer** - Can browse and purchase products
- **seller** - Can list products (after admin approval)
- **admin** - Full access (created via `createsuperuser`)

## Database Setup

Create the PostgreSQL database before running migrations:

```bash
# Using default settings (localhost:5432, postgres/123456, luizstores_db)
python scripts/create_db.py

# Or with custom credentials
python scripts/create_db.py --host localhost --port 5432 --user postgres --password yourpassword --dbname luizstores_db
```

Then run migrations:
```bash
python manage.py migrate
```

## Docker Setup

Run the entire stack (PostgreSQL, Redis, API, Celery) with Docker:

1. Copy environment file:
   ```bash
   cp .env.docker.example .env.docker
   # Edit .env.docker with your values
   ```

2. Build and start all services:
   ```bash
   docker-compose up --build
   ```

3. Access the API:
   - API: http://localhost:8000
   - Swagger Docs: http://localhost:8000/api/docs/
   - Admin: http://localhost:8000/admin/

4. Create superuser (in a new terminal):
   ```bash
   docker-compose exec luizstores-api python manage.py createsuperuser
   ```

5. Stop all services:
   ```bash
   docker-compose down
   ```

6. Stop and remove all data (volumes):
   ```bash
   docker-compose down -v
   ```

### Docker Services

| Service | Port | Description |
|---------|------|-------------|
| `luizstores-api` | 8000 | Django REST API |
| `luizstores-db` | 5432 | PostgreSQL database |
| `luizstores-redis` | 6379 | Redis (cache/Celery) |
| `luizstores-celery` | - | Celery worker |

## Deployment

### Render

1. Create new Web Service from GitHub repo
2. Set root directory to `backend`
3. Add environment variables
4. Deploy!

See `render.yaml` for full blueprint.

### Railway

1. Create new project from GitHub
2. Add PostgreSQL and Redis services
3. Set environment variables
4. Deploy!
