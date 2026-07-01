# Service Operations Platform

A Python command-line application that models an internal business support system for managing service tickets, employees, company assets, SLA deadlines, audit logs and operational reports.

## Features

- Create service tickets
- Set priority levels: Low, Medium, High and Critical
- Automatic SLA deadline calculation
- Search and filter tickets by ID, priority, status, employee or keyword
- Update ticket status
- Assign tickets to employees
- View ticket history
- Add and view employees
- View employee workload
- Add and view company assets
- Dashboard with ticket, employee, asset and SLA statistics
- Analytics showing resolved tickets and average resolution time
- Export ticket reports to CSV
- Audit log for system activity
- Basic automated tests with pytest

## Technologies Used

- Python
- JSON
- CSV
- Datetime
- File handling
- Pytest
- Git and GitHub

## How To Run

```bash
python main.py
```

## Running Tests

```bash
pytest
```

## Future Improvements

- Convert into a Flask web app
- Add SQLite database storage
- Add user authentication
- Add Docker support
- Add GitHub Actions for automated testing
- Add charts for analytics
