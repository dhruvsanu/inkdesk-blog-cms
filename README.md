# InkDesk — Blog & Content Management System

**VINIX Full Stack Development Internship · Task 6 | Dhruv Mishra**

[Interactive website demo](https://dhruvsanu.github.io/inkdesk-blog-cms/)

InkDesk combines a mobile-friendly editorial journal and a content studio in one application. Readers explore published articles, while editors create, edit, publish, unpublish and delete content.

## Features

- Responsive blue, white and yellow editorial layout with accessible form labels and keyboard focus
- Search by title, author, summary and body; category filters; article reading pages
- Content studio with real article counts and publication status filters
- Article editor with live word count, drafts, publication and delete confirmation
- SQLite persistence, parameterized SQL, field validation and same-origin mutation checks
- Interactive GitHub Pages demo with browser-local storage

## Run the full stack locally

Requirements: Python 3.10+; no external packages.

```bash
git clone https://github.com/dhruvsanu/inkdesk-blog-cms.git
cd inkdesk-blog-cms
python server.py
```

Open http://127.0.0.1:8080. The database is initialized with original example articles on first run. Open **Studio** or **Write article** to manage content.

## Architecture

```mermaid
flowchart LR
  A[Responsive browser UI] --> B[Python HTTP API]
  B --> C[(SQLite database)]
  A -. GitHub Pages demo .-> D[LocalStorage]
```

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | /api/posts | Published articles |
| GET | /api/admin/posts | Local editor article list |
| POST | /api/admin/posts | Create draft or published article |
| PUT | /api/admin/posts/:id | Update content or publish status |
| DELETE | /api/admin/posts/:id | Delete an article |

## Tests

```bash
python -m unittest -v
node --check app.js
```

Tests cover public draft exclusion, creation and publication, deletion, invalid input, database persistence, private-file protection and cross-origin mutation protection.

## Deployment scope

GitHub Pages hosts a static interactive demo, not the Python server. Demo edits persist only in the current browser. The local full-stack application uses a real SQLite database and binds exclusively to loopback. It is a single-user learning project, not an authenticated multi-user production CMS. Public deployment of the backend would require authentication, authorization, HTTPS and operational safeguards. Sample content is original demonstration material.

## Project files

- `index.html`, `style.css`, `app.js` — interface and interactions
- `seed.json` — original sample articles
- `server.py` — REST API and database initialization
- `test_server.py` — integration tests
