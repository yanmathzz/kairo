# Kairo

**Focus on what moves the needle.**

Kairo is a modern, minimalist task manager built as a full-stack web application. Designed to look and feel like a real SaaS product — clean interface, smooth interactions, and a clear visual hierarchy inspired by tools like Linear, Notion, and Asana.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-000000?style=flat-square&logo=flask)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-Custom%20Design%20System-6366f1?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

---

## Features

- **Full CRUD** — create, view, edit, and delete tasks
- **Status pipeline** — move tasks through `A fazer → Em progresso → Concluída`
- **Priority levels** — Low / Medium / High / Urgent with semantic color coding
- **Dashboard metrics** — total tasks, per-status counts, and completion progress bar
- **Filters & search** — filter by status, priority, sort order; live search by title
- **Recent activity** — last 8 updated tasks displayed on the dashboard
- **Inline status toggle** — advance a task's status directly from the card
- **Delete confirmation** — animated dialog prevents accidental deletion
- **Responsive design** — works on mobile, tablet, and desktop
- **Animated UI** — staggered card entrance, hover effects, smooth transitions
- **Zero external CSS frameworks** — fully custom design system with CSS variables

---

## Tech Stack

| Layer      | Technology                          |
|------------|-------------------------------------|
| Backend    | Python 3.10+ / Flask 3.0            |
| ORM        | SQLAlchemy 2.0 via Flask-SQLAlchemy |
| Database   | SQLite (file-based, zero config)    |
| Frontend   | HTML5 + CSS3 (custom) + Vanilla JS  |
| Typography | Inter + Plus Jakarta Sans (Google Fonts) |

---

## Getting Started

### Prerequisites

- Python 3.10 or higher
- pip

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/your-username/kairo.git
cd kairo

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate           # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application
python app.py
```

Open your browser at **http://127.0.0.1:5000**

The SQLite database (`kairo.db`) is created automatically on first run.

### Environment Variables (optional)

| Variable       | Default                        | Description                      |
|----------------|--------------------------------|----------------------------------|
| `SECRET_KEY`   | `kairo-dev-secret-...`         | Flask session secret (change in prod) |
| `DATABASE_URL` | `sqlite:///kairo.db`           | SQLAlchemy database URI          |

---

## Project Structure

```
kairo/
├── app.py                      # Flask routes and application factory
├── models.py                   # SQLAlchemy Task model
├── config.py                   # Application configuration
├── requirements.txt
├── README.md
├── static/
│   ├── css/
│   │   └── style.css           # Full custom design system (~500 lines)
│   └── js/
│       └── main.js             # Vanilla JS interactions
└── templates/
    ├── base.html               # Base layout with navbar and flash messages
    ├── index.html              # Dashboard: stats, filters, task grid
    ├── task_detail.html        # Individual task view
    ├── task_form.html          # Create / edit form
    └── partials/
        ├── task_card.html      # Reusable task card component
        └── navbar.html         # Top navigation bar
```

---

## Design Decisions

- **No CSS framework** — the entire visual layer is a hand-crafted design system using CSS custom properties, giving full control over every detail.
- **Single-user by design** — no authentication complexity. The `Task` model includes a commented `user_id` field for straightforward future multi-user extension.
- **Indigo accent (#6366f1)** — chosen for its alignment with modern developer tools (Linear, etc.) and high contrast against neutral backgrounds.
- **Dedicated task page** — each task lives at its own URL (`/tasks/<id>`), enabling clean deep-linking and a better portfolio showcase.

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

*Built with Flask and a lot of attention to detail.*
