# Job Tracker

A lightweight Flask web application for tracking job applications, linking tailored master resumes, storing application screenshots, and filtering pipeline status.

## Features

- **Application Logging (`POST /add`):** Store company, role, posting link, platform, location, employment type, application status, linked master resume, and screenshot attachments.
- **Master Resume Management (`POST /upload_resume`, `GET /download/master/<filename>`):** Upload and reuse master resumes across applications.
- **Search, Filter & Pagination (`GET /`):** Filter by company name, location type, employment type, and status with 10-item pagination.
- **Status Updates & Previews:** Update application status inline (`POST /update/<company>/<job_folder>`) and preview uploaded screenshots (`GET /preview/<company>/<job_folder>/<filename>`).

## Project Structure

```text
Tracker/
├── app.py
└── templates/
    └── index.html
```

## Quick Start

```bash
pip install flask
python app.py
```

Open `http://127.0.0.1:5000` in your browser. Data is stored locally in `applications/` and `resumes/`.
