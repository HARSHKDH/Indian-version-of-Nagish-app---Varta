# Varta – Multilingual Chat App for India

## Quick review

[![CI](https://github.com/HARSHKDH/Indian-version-of-Nagish-app---Varta/actions/workflows/ci.yml/badge.svg)](https://github.com/HARSHKDH/Indian-version-of-Nagish-app---Varta/actions/workflows/ci.yml) · [Workflow results and preview artifacts](https://github.com/HARSHKDH/Indian-version-of-Nagish-app---Varta/actions/workflows/ci.yml) · [Author portfolio](https://harshkdh.github.io/)

**Verification:** Django tests and system checks; authentication, history isolation and mocked communication services.

**Demo scope:** Authentication screen; external speech/translation services require configuration. When a preview job succeeds, its screenshot is available under the workflow run’s Artifacts section.

### Application screenshot

![Varta sign-in screen](docs/screenshots/varta.jpg)

Actual browser capture from [this CI run](https://github.com/HARSHKDH/Indian-version-of-Nagish-app---Varta/actions/runs/52137313630). This captures the sign-in page, not a live communication session.

### Reproduce locally

Requirements: Python 3.12. Run from the repository root; see the detailed setup below for environment variables and backend configuration.

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py test
python manage.py runserver
```


**Varta** is a Django‑based web application that provides a simple chat interface tailored for the deaf and mute community in India. It supports multiple Indian languages, quick‑response shortcuts, and basic user settings, enabling users to communicate efficiently and securely.

---

## Table of Contents
- [Why Varta Exists](#why-varta-exists)
- [Tech Stack](#tech-stack)
- [Features](#features)
- [Installation](#installation)
- [Running the Development Server](#running-the-development-server)
- [Usage Example](#usage-example)
- [Contributing](#contributing)
---

## Why Varta Exists
Communication is a fundamental human right, yet many deaf and mute individuals in India face barriers due to language diversity and limited accessibility tools. Varta aims to bridge that gap by offering a lightweight, multilingual chat platform that is easy to use and deploy.

---

## Tech Stack
- **Python 3**
- **Django 5.2** – core web framework
- **Django Channels** – WebSocket support for real‑time messaging
- **SQLite** – default development database (can be swapped for PostgreSQL, MySQL, etc.)
- **HTML/CSS** – front‑end templates located in `varta/templates/varta/`
- **ASGI** – asynchronous server gateway interface for handling WebSocket connections

---

## Features

```mermaid
flowchart LR
    A[Browser chat and settings] --> B[Django views and auth]
    A <-->|WebSocket| C[Django Channels / ASGI]
    B --> D[(Development SQLite or production PostgreSQL)]
    C --> D
```


- **Multilingual chat** – messages can be typed in any Indian language supported by the browser.
- **Quick responses** – pre‑defined short replies that can be inserted with a single click.
- **User authentication** – simple login/logout flow (see `varta/templates/varta/auth.html`).
- **Conversation view** – real‑time chat interface powered by Django Channels (`varta/consumer.py`).
- **User settings** – basic preferences page (`varta/templates/varta/settings.html`).
- **Exportable conversations** – conversations can be saved/exported for later reference (implementation present in the views).

---

## Installation
> **Prerequisite:** Python 3.12 and pip.

1. **Clone the repository**
   ```bash
   git clone https://github.com/HARSHKDH/Indian-version-of-Nagish-app---Varta.git
   cd Indian-version-of-Nagish-app---Varta
   ```

2. **Create a virtual environment** (optional but recommended)
   ```bash
   python -m venv venv
   source venv/bin/activate   # On Windows use `venv\Scripts\activate`
   ```

3. **Install the required Python packages**
   ```bash
   pip install -r requirements.txt
   ```
   *If `requirements.txt` is missing, install Django and Channels manually:*
   ```bash
   pip install Django channels daphne
   ```

4. **Apply database migrations**
   ```bash
   DJANGO_DEBUG=true python manage.py migrate
   ```

---

## Running the Development Server
Start the development server (ASGI support is provided by Daphne) with:
```bash
DJANGO_DEBUG=true python manage.py runserver
```
The server will be available at `http://127.0.0.1:8000/`.

---

## Usage Example
1. Open your browser and navigate to `http://127.0.0.1:8000/`.
2. You will be presented with the authentication page. Register or log in.
3. After logging in, you are taken to the conversation view where you can:
   - Type messages in any supported language.
   - Click a quick‑response button to insert a predefined reply.
   - Access the settings page via the navigation menu.
4. To stop the server, press `Ctrl+C` in the terminal.

---

## Contributing
Contributions are welcome! If you find a bug or want to add a feature, please:
1. Fork the repository.
2. Create a new branch for your changes.
3. Submit a pull request with a clear description of what you changed and why.

---

## License
This project is licensed under the MIT License. See the `LICENSE` file for details.

## Production hosting

Use a single ASGI service (Daphne) with Python 3.12. Build: `pip install -r requirements.txt`. Start: `sh start.sh`. Set these environment variables through the hosting provider, never in Git:
- `DJANGO_SECRET_KEY`: a fresh cryptographically random secret.
- `DJANGO_ALLOWED_HOSTS`: the actual host, or use Render's automatically supplied hostname.
- `DATABASE_URL`: a persistent PostgreSQL database URL. Production refuses to run without this setting.

The service uses a single-process in-memory channel layer; multiple replicas require a shared layer. Browser speech, gTTS and MyMemory translation depend on external provider/browser availability and quotas. SQLite is development-only; never upload the existing development database or generated audio to production.


## Accessibility and project verification

The project supports multilingual communication and common accessibility-oriented flows; it is not a certified assistive technology. Use two test accounts to check chat delivery, quick responses and settings. Run `python manage.py check` and `python manage.py test` with `DJANGO_DEBUG=true` locally. The Varta poster was presented at the International Symposia on Data Science and Machine Learning, November 2025.
