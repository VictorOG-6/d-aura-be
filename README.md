# D'Aura API

FastAPI backend for the D'Aura e-commerce platform: products, cart,
orders, payments (Paystack), auth, and admin dashboard APIs.

## Quick start

```bash
cp .env.example .env
make setup
```

- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs

## Documentation

| Topic                  | Location                                   |
| ---------------------- | ------------------------------------------ |
| Local development      | [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) |
| CI/CD & GitHub Actions | [docs/CI_CD.md](docs/CI_CD.md)             |

## Quality checks

CI runs on push and pull requests (see [docs/CI_CD.md](docs/CI_CD.md)):

- **Ruff** — lint and import order
- **Black** — Python formatting
- **Prettier** — YAML, Markdown, JSON
- **pytest** — unit tests
- **Docker** — production image build

Local one-liners:

```bash
pip install -r requirements-dev.txt && ruff check . && black --check . && pytest
npm ci && npm run format:check
```

## Stack

- FastAPI, SQLModel, Alembic, PostgreSQL, Redis
- Docker Compose for local services

## License

Proprietary — D'Aura.
