# Django + Inertia + React + shadcn/ui Starter Kit

A full-stack starter for building web apps with **Django** on the backend and **React** on the frontend, glued together by **Inertia.js** — no separate API, no separate SPA deployment. It ships with a production-ready **admin console** built on **shadcn/ui**: users, groups, permissions, light and dark themes.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/dashboard-dark.png">
  <img alt="Admin dashboard" src="docs/images/dashboard-light.png">
</picture>

## Features

- **Django 6** owns routing, authentication, permissions and validation
- **Inertia.js 2 + React 18** for SPA-speed navigation with server-side routing
- **shadcn/ui** (new-york, zinc) with the Geist font, light and dark themes
- **Admin console** — collapsible sidebar, breadcrumbs, ⌘K command palette, toasts, responsive mobile layout
- **User & group management** — search, sorting, pagination, validation, safe deletes
- **Budget request portal** — client submissions and tracking, manager approval queues, admin funding summaries and request deletion
- **Secure by default** — Django model permissions, superuser-only privilege changes, self-lockout protection, password validation, login throttling, CSRF
- **Clean architecture** — views → services → selectors / policies, with DTOs at the boundaries ([details](docs/architecture.md))
- **Celery + Redis** for background jobs, with **Celery Beat** schedules editable in Django admin
- **Vite 7** dev server with HMR and manifest-based production builds
- **Tested** — 100+ Django tests, ESLint and Vitest on the frontend

## Screenshots

| Sign in | Users |
|---|---|
| ![Sign in page](docs/images/login-light.png) | ![Users list](docs/images/users-light.png) |
| **Edit user** | **Command palette (⌘K)** |
| ![Edit user form](docs/images/user-edit-light.png) | ![Command palette](docs/images/command-dark.png) |
| **Groups** | **Collapsed sidebar** |
| ![Groups list](docs/images/groups-dark.png) | ![Collapsed sidebar](docs/images/collapsed-light.png) |

<p>
  <img alt="Mobile dashboard" src="docs/images/mobile-light.png" width="260">
  &nbsp;
  <img alt="Mobile navigation" src="docs/images/mobile-nav-dark.png" width="260">
</p>

More in the [screenshot gallery](docs/screenshots.md).

## Quick start

**Requirements:** Python 3.12+, [uv](https://github.com/astral-sh/uv), and Node.js 20.19+.

```bash
git clone https://github.com/devhsb-alam/django-react-boilerplate.git
cd django-react-boilerplate

# Install backend and frontend dependencies
uv sync
cd starterkit/frontend
npm install
cd ../..

# Optional local overrides. Settings read the process environment directly;
# the repository does not load a .env file automatically.
export DJANGO_DEBUG=true
export DJANGO_SQLITE_PATH=starterkit/db.sqlite3
export VITE_DEV_MODE=true
export VITE_DEV_SERVER_URL=http://localhost:5173

# Apply database schema and seed the Client, Manager and Admin role groups
uv run python starterkit/manage.py migrate
uv run python starterkit/manage.py createsuperuser
```

Start Django in one terminal:

```bash
uv run python starterkit/manage.py runserver 127.0.0.1:8000
```

Start Vite in a second terminal:

```bash
cd starterkit/frontend
npm run dev
```

Open **http://127.0.0.1:8000/** for the landing page, **http://127.0.0.1:8000/admin/login/** for the admin console, or **http://127.0.0.1:8000/login/** for the budget portal. Create users and assign them the `Client`, `Manager`, or `Admin` group in the admin console; each role receives its corresponding portal experience.

### Environment configuration

Local defaults use SQLite at `starterkit/db.sqlite3`, enable Django debug mode, and use the Vite dev server at `http://localhost:5173`. Set variables in the shell or deployment environment; see [all supported settings](docs/configuration.md).

| Variable | Local value | Production guidance |
|---|---|---|
| `DJANGO_DEBUG` | `true` | Set to `false`. |
| `DJANGO_SECRET_KEY` | Development-only fallback | Set a private, securely generated value; required when debug is off. |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Set the deployed host names. |
| `DJANGO_SQLITE_PATH` | `starterkit/db.sqlite3` | Optional SQLite path; configure the database backend separately for PostgreSQL. |
| `VITE_DEV_MODE` | Same as `DJANGO_DEBUG` | Build frontend assets and set to `false`. |
| `VITE_DEV_SERVER_URL` | `http://localhost:5173` | Needed only when serving development assets; set consistently for Django and Vite. |

For production deployment, static asset collection, TLS, and additional security settings, follow [Deployment](docs/deployment.md).

Background jobs need Redis, a Celery worker and Beat. Start Redis with `docker compose up -d`, then run everything at once with `uvx honcho -f Procfile.dev start` (see [Background tasks](docs/background-tasks.md)).

The full walkthrough is in [Getting started](docs/getting-started.md).

## Architecture and trade-offs

Django is authoritative for routes, authentication, authorization, validation, and budget-request state. Inertia views parse input and call one service; services enforce role policies and coordinate transactions; selectors own ORM queries; immutable DTOs carry inputs and results. React pages render Inertia props and use Django route names, with existing shadcn/ui and Tailwind components for presentation.

Current scope trade-offs:

- Budget-request lists load all matching requests without pagination; add server-side pagination before using this workflow with large datasets.
- Amounts are stored as decimal values without a currency field or currency conversion.
- Each request stores its current decision and reviewer metadata; there is no separate, immutable decision audit log or multi-stage approval history.
- Local development uses SQLite. Production database and deployment settings must be configured for the target environment.

See [Architecture](docs/architecture.md) for broader layer boundaries.

## Documentation

| Guide | What's inside |
|---|---|
| [Getting started](docs/getting-started.md) | Install, run, create an admin, project layout |
| [Architecture](docs/architecture.md) | Layers and rules, request lifecycle, adding a feature step by step |
| [Permissions](docs/permissions.md) | Who can do what in the admin and how to change it |
| [Frontend](docs/frontend.md) | Admin shell, pages, shadcn/ui components, routes, theming |
| [Background tasks](docs/background-tasks.md) | Celery workers, Beat schedules, Redis |
| [Configuration](docs/configuration.md) | Environment variables |
| [Deployment](docs/deployment.md) | Production build, static files, security checklist |
| [Testing](docs/testing.md) | Running and writing backend and frontend tests |

## Project structure

```
starterkit/
├── main/                     # Django project: settings, urls, middleware, Celery app, route map
├── apps/system/              # Maintenance services and Celery tasks
├── apps/admin_panel/         # Admin console
│   ├── api/                  #   views: parse request → call one service → respond
│   ├── services/             #   business logic and page props
│   ├── selectors/            #   all ORM queries
│   ├── domain/               #   permission policies
│   ├── dto/                  #   immutable input/output containers
│   ├── infrastructure/       #   adapters for external systems (cache)
│   └── tests/
├── apps/budget_requests/     # Role-scoped client, manager and admin workflows
├── frontend/                 # React + Vite + Inertia
│   ├── Pages/                #   one component per Inertia page
│   ├── Layouts/              #   AdminLayout, AuthLayout
│   ├── Components/           #   ui/ (shadcn/ui), admin/ (app components)
│   ├── composables/          #   React hooks
│   └── lib/                  #   pure helpers (+ unit tests)
├── templates/base.html       # Inertia root template
└── manage.py
```

## Tests

```bash
uv run python starterkit/manage.py test      # backend

cd starterkit/frontend
npm run lint && npm test                      # frontend
```

## License

MIT. Use this starter for personal or commercial projects.
