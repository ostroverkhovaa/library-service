# 📚 Library Service API

RESTful API for an online library management system built with **Django** and **Django REST Framework**. Replaces manual paper-based tracking with automated book inventory management, JWT user authentication, book borrowing tracking, and real-time Telegram notifications for library administrators.

## ✨Features

- **📖Books Service**: Full CRUD operations for books. Public read access for all users; write operations restricted to admin users.
- **👤Users Service**: Custom email-based user model, registration, profile management, and JWT authentication configured with a custom `Authorize` header for seamless browser testing with ModHeader.
- **🔄Borrowings Service**:
  - Create borrowings with automatic inventory validation and atomic decrement.
  - Return borrowings with duplicate-return protection and automatic inventory increment.
  - Role-based access & filtering: regular users can view only their own borrowings; admins see all borrowings or filter by user. Both roles can filter by active status.
- **🔔Telegram Notifications**: Instant notifications sent to a designated Telegram chat via Telegram Bot API whenever a new borrowing is created.
- **📄API Documentation**: Interactive Swagger UI and ReDoc powered by `drf-spectacular`.

## Tech Stack

- 🐍 Python 3.13 / Django / Django REST Framework
- 🔐 Simple JWT (`djangorestframework-simplejwt`)
- 📘 Swagger / OpenAPI (`drf-spectacular`)
- 🤖 Telegram Bot API (`requests`, `python-dotenv`)
- 📝 Unit Testing (`APITestCase`)

## 🚀 Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/ostroverkhovaa/library-service.git
   cd library-service
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Linux/macOS
   .venv\Scripts\activate     # Windows
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   Copy `.env.sample` to `.env` and fill in your credentials:
   ```bash
   cp .env.sample .env
   ```
   Required variables:
   - `SECRET_KEY` — Django secret key
   - `DEBUG` — `True` for development, `False` for production
   - `TELEGRAM_BOT_TOKEN` — Token obtained from `@BotFather`
   - `TELEGRAM_CHAT_ID` — Target Telegram group/chat ID

5. **Apply database migrations and create a superuser:**
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

6. **Run the development server:**
   ```bash
   python manage.py runserver
   ```

## 🔑 Authentication (ModHeader / Swagger)

This API uses JWT authentication with a custom **`Authorize`** header instead of the default `Authorization` header:
1. Obtain an access token via `POST /api/user/token/`.
2. Add the request header: `Authorize: Bearer <your_access_token>`.

## 🌐 API Endpoints

| Method | Endpoint                       | Description | Access |
| :--- |:-------------------------------| :--- | :--- |
| `GET` | `/api/books/`                  | List all books | Public |
| `POST` | `/api/books/`                  | Add a new book | Admin only |
| `GET` | `/api/books/<id>/`             | Retrieve book details | Public |
| `PUT/PATCH/DELETE` | `/api/books/<id>/`             | Update or delete a book | Admin only |
| `POST` | `/api/user/register/`          | Register a new user | Public |
| `POST` | `/api/user/token/`             | Obtain JWT access & refresh tokens | Public |
| `POST` | `/api/user/token/refresh/`     | Refresh JWT access token | Public |
| `POST` | `/api/user/token/verify/`      | Verify JWT token validity | Public |
| `GET/PUT/PATCH` | `/api/user/me/`                | View or update current user profile | Authenticated |
| `GET` | `/api/borrowings/`             | List borrowings (`?is_active=`, `?user_id=`) | Authenticated |
| `POST` | `/api/borrowings/`             | Borrow a book (`inventory -= 1`) | Authenticated |
| `GET` | `/api/borrowings/<id>/`        | Retrieve borrowing details | Owner / Admin |
| `POST` | `/api/borrowings/<id>/return/` | Return a borrowed book (`inventory += 1`) | Owner / Admin |
| `GET` | `/api/doc/swagger/`            | Interactive Swagger API documentation | Public |
| `GET` | `/api/doc/redoc/`              | ReDoc API documentation | Public |

## 📝 Running Tests

```bash
python manage.py test
```