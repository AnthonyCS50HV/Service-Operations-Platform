from datetime import datetime, timedelta

SLA_HOURS = {
    "critical": 4,
    "high": 24,
    "medium": 72,
    "low": 168
}

def calculate_due_date(priority):
    return datetime.now() + timedelta(hours=SLA_HOURS[priority])

def test_critical_sla():
    due = calculate_due_date("critical")
    assert due > datetime.now()

def test_low_sla():
    due = calculate_due_date("low")
    assert due > datetime.now()