
import json
import csv
from pathlib import Path
from datetime import datetime, timedelta

DATA_DIR = Path("data")
REPORTS_DIR = Path("reports")

TICKETS_FILE = DATA_DIR / "tickets.json"
EMPLOYEES_FILE = DATA_DIR / "employees.json"
ASSETS_FILE = DATA_DIR / "assets.json"
AUDIT_FILE = DATA_DIR / "audit_log.json"

DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

SLA_HOURS = {
    "critical": 4,
    "high": 24,
    "medium": 72,
    "low": 168
}

VALID_STATUSES = ["open", "in progress", "resolved"]


def setup_files():
    DATA_DIR.mkdir(exist_ok=True)
    REPORTS_DIR.mkdir(exist_ok=True)
    for file_path in [TICKETS_FILE, EMPLOYEES_FILE, ASSETS_FILE, AUDIT_FILE]:
        if not file_path.exists():
            save_data(file_path, [])


def load_data(file_path):
    if not file_path.exists():
        return []
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError:
        return []


def save_data(file_path, data):
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


def get_next_id(items):
    if not items:
        return 1
    return max(item["id"] for item in items) + 1


def get_current_time():
    return datetime.now().strftime(DATE_FORMAT)


def parse_time(value):
    return datetime.strptime(value, DATE_FORMAT)


def calculate_due_date(priority, created_at=None):
    if priority not in SLA_HOURS:
        raise ValueError("Invalid priority.")
    created = created_at or datetime.now()
    return created + timedelta(hours=SLA_HOURS[priority])


def add_audit_log(action, details):
    logs = load_data(AUDIT_FILE)
    logs.append({
        "timestamp": get_current_time(),
        "action": action,
        "details": details
    })
    save_data(AUDIT_FILE, logs)


def add_ticket_history(ticket, action, details):
    ticket.setdefault("history", [])
    ticket["history"].append({
        "timestamp": get_current_time(),
        "action": action,
        "details": details
    })


def get_ticket_sla_status(ticket):
    if ticket["status"] == "resolved":
        return "resolved"

    now = datetime.now()
    due_at = parse_time(ticket["due_at"])
    hours_remaining = (due_at - now).total_seconds() / 3600

    if hours_remaining < 0:
        return "overdue"
    if hours_remaining <= 24:
        return "due soon"
    return "on track"


def print_ticket(ticket):
    print("-" * 55)
    print(f"ID: {ticket['id']}")
    print(f"Title: {ticket['title']}")
    print(f"Description: {ticket['description']}")
    print(f"Priority: {ticket['priority'].title()}")
    print(f"Status: {ticket['status'].title()}")
    print(f"Assigned To: {ticket['assigned_to']}")
    print(f"Created At: {ticket['created_at']}")
    print(f"Due At: {ticket['due_at']}")
    print(f"SLA Status: {get_ticket_sla_status(ticket).title()}")


def create_ticket():
    tickets = load_data(TICKETS_FILE)

    title = input("Ticket title: ").strip()
    description = input("Description: ").strip()
    priority = input("Priority (low/medium/high/critical): ").strip().lower()

    if not title or not description:
        print("Title and description cannot be empty.")
        return

    if priority not in SLA_HOURS:
        print("Invalid priority.")
        return

    created_at = datetime.now()
    due_at = calculate_due_date(priority, created_at)

    ticket = {
        "id": get_next_id(tickets),
        "title": title,
        "description": description,
        "priority": priority,
        "status": "open",
        "assigned_to": "Unassigned",
        "created_at": created_at.strftime(DATE_FORMAT),
        "due_at": due_at.strftime(DATE_FORMAT),
        "resolved_at": None,
        "history": []
    }

    add_ticket_history(ticket, "Ticket Created", f"Created with {priority} priority.")
    tickets.append(ticket)
    save_data(TICKETS_FILE, tickets)
    add_audit_log("Ticket Created", f"Ticket #{ticket['id']} created.")
    print("Ticket created successfully.")


def view_tickets():
    tickets = load_data(TICKETS_FILE)
    if not tickets:
        print("No tickets found.")
        return
    for ticket in tickets:
        print_ticket(ticket)


def search_tickets():
    tickets = load_data(TICKETS_FILE)
    if not tickets:
        print("No tickets found.")
        return

    print("\nSearch Tickets")
    print("1. Search by ticket ID")
    print("2. Filter by priority")
    print("3. Filter by status")
    print("4. Filter by assigned employee")
    print("5. Search by title keyword")

    choice = input("Choose search option: ").strip()
    results = []

    if choice == "1":
        try:
            ticket_id = int(input("Ticket ID: "))
            results = [t for t in tickets if t["id"] == ticket_id]
        except ValueError:
            print("Invalid ID.")
            return
    elif choice == "2":
        priority = input("Priority (low/medium/high/critical): ").strip().lower()
        results = [t for t in tickets if t["priority"] == priority]
    elif choice == "3":
        status = input("Status (open/in progress/resolved): ").strip().lower()
        results = [t for t in tickets if t["status"] == status]
    elif choice == "4":
        employee = input("Employee name: ").strip().lower()
        results = [t for t in tickets if t["assigned_to"].lower() == employee]
    elif choice == "5":
        keyword = input("Keyword: ").strip().lower()
        results = [t for t in tickets if keyword in t["title"].lower()]
    else:
        print("Invalid option.")
        return

    if not results:
        print("No matching tickets found.")
        return

    for ticket in results:
        print_ticket(ticket)


def update_ticket_status():
    tickets = load_data(TICKETS_FILE)

    try:
        ticket_id = int(input("Enter ticket ID: "))
    except ValueError:
        print("Invalid ticket ID.")
        return

    new_status = input("New status (open/in progress/resolved): ").strip().lower()
    if new_status not in VALID_STATUSES:
        print("Invalid status.")
        return

    for ticket in tickets:
        if ticket["id"] == ticket_id:
            old_status = ticket["status"]
            ticket["status"] = new_status

            if new_status == "resolved" and ticket["resolved_at"] is None:
                ticket["resolved_at"] = get_current_time()

            add_ticket_history(ticket, "Status Updated", f"{old_status} -> {new_status}")
            save_data(TICKETS_FILE, tickets)
            add_audit_log("Ticket Updated", f"Ticket #{ticket_id}: {old_status} -> {new_status}.")
            print("Ticket updated successfully.")
            return

    print("Ticket not found.")


def assign_ticket():
    tickets = load_data(TICKETS_FILE)
    employees = load_data(EMPLOYEES_FILE)

    try:
        ticket_id = int(input("Enter ticket ID: "))
    except ValueError:
        print("Invalid ticket ID.")
        return

    employee_name = input("Assign to employee name: ").strip()
    employee_exists = any(emp["name"].lower() == employee_name.lower() for emp in employees)

    if not employee_exists:
        print("Employee not found. Add employee first.")
        return

    for ticket in tickets:
        if ticket["id"] == ticket_id:
            old_assignee = ticket["assigned_to"]
            ticket["assigned_to"] = employee_name
            add_ticket_history(ticket, "Ticket Assigned", f"{old_assignee} -> {employee_name}")
            save_data(TICKETS_FILE, tickets)
            add_audit_log("Ticket Assigned", f"Ticket #{ticket_id} assigned to {employee_name}.")
            print("Ticket assigned successfully.")
            return

    print("Ticket not found.")


def view_ticket_history():
    tickets = load_data(TICKETS_FILE)

    try:
        ticket_id = int(input("Enter ticket ID: "))
    except ValueError:
        print("Invalid ticket ID.")
        return

    for ticket in tickets:
        if ticket["id"] == ticket_id:
            history = ticket.get("history", [])
            if not history:
                print("No history found for this ticket.")
                return

            print(f"\nHistory for Ticket #{ticket_id}")
            for item in history:
                print("-" * 40)
                print(f"Time: {item['timestamp']}")
                print(f"Action: {item['action']}")
                print(f"Details: {item['details']}")
            return

    print("Ticket not found.")


def add_employee():
    employees = load_data(EMPLOYEES_FILE)

    name = input("Employee name: ").strip()
    department = input("Department: ").strip()
    role = input("Role: ").strip()

    if not name or not department or not role:
        print("All fields are required.")
        return

    employee = {
        "id": get_next_id(employees),
        "name": name,
        "department": department,
        "role": role
    }

    employees.append(employee)
    save_data(EMPLOYEES_FILE, employees)
    add_audit_log("Employee Added", f"{name} added to employee list.")
    print("Employee added successfully.")


def view_employees():
    employees = load_data(EMPLOYEES_FILE)
    if not employees:
        print("No employees found.")
        return

    for employee in employees:
        print("-" * 40)
        print(f"ID: {employee['id']}")
        print(f"Name: {employee['name']}")
        print(f"Department: {employee['department']}")
        print(f"Role: {employee['role']}")


def employee_workload():
    tickets = load_data(TICKETS_FILE)
    employees = load_data(EMPLOYEES_FILE)

    if not employees:
        print("No employees found.")
        return

    print("\nEmployee Workload")
    print("-" * 55)

    for employee in employees:
        assigned = [t for t in tickets if t["assigned_to"].lower() == employee["name"].lower()]
        open_tickets = [t for t in assigned if t["status"] != "resolved"]
        resolved = [t for t in assigned if t["status"] == "resolved"]

        print(f"{employee['name']} ({employee['role']})")
        print(f"Assigned Tickets: {len(assigned)}")
        print(f"Open Tickets: {len(open_tickets)}")
        print(f"Resolved Tickets: {len(resolved)}")
        print("-" * 55)


def add_asset():
    assets = load_data(ASSETS_FILE)

    asset_name = input("Asset name: ").strip()
    asset_type = input("Asset type: ").strip()
    assigned_to = input("Assigned to: ").strip()

    if not asset_name or not asset_type or not assigned_to:
        print("All fields are required.")
        return

    asset = {
        "id": get_next_id(assets),
        "asset_name": asset_name,
        "asset_type": asset_type,
        "assigned_to": assigned_to,
        "status": "active"
    }

    assets.append(asset)
    save_data(ASSETS_FILE, assets)
    add_audit_log("Asset Added", f"{asset_name} assigned to {assigned_to}.")
    print("Asset added successfully.")


def view_assets():
    assets = load_data(ASSETS_FILE)
    if not assets:
        print("No assets found.")
        return

    for asset in assets:
        print("-" * 40)
        print(f"ID: {asset['id']}")
        print(f"Asset: {asset['asset_name']}")
        print(f"Type: {asset['asset_type']}")
        print(f"Assigned To: {asset['assigned_to']}")
        print(f"Status: {asset['status']}")


def dashboard():
    tickets = load_data(TICKETS_FILE)
    employees = load_data(EMPLOYEES_FILE)
    assets = load_data(ASSETS_FILE)

    open_tickets = [t for t in tickets if t["status"] != "resolved"]
    resolved_tickets = [t for t in tickets if t["status"] == "resolved"]
    overdue = [t for t in open_tickets if get_ticket_sla_status(t) == "overdue"]
    due_soon = [t for t in open_tickets if get_ticket_sla_status(t) == "due soon"]

    print("\nSERVICE OPERATIONS DASHBOARD")
    print("=" * 55)
    print(f"Total Tickets: {len(tickets)}")
    print(f"Open Tickets: {len(open_tickets)}")
    print(f"Resolved Tickets: {len(resolved_tickets)}")
    print("-" * 55)
    for priority in ["critical", "high", "medium", "low"]:
        count = len([t for t in tickets if t["priority"] == priority])
        print(f"{priority.title()}: {count}")
    print("-" * 55)
    print(f"Overdue Tickets: {len(overdue)}")
    print(f"Due Soon Tickets: {len(due_soon)}")
    print(f"Employees: {len(employees)}")
    print(f"Assets: {len(assets)}")
    print("=" * 55)

    if overdue:
        print("\nSLA WARNINGS - OVERDUE")
        for ticket in overdue:
            print(f"Ticket #{ticket['id']} | {ticket['title']} | Priority: {ticket['priority'].title()} | Assigned: {ticket['assigned_to']}")

    if due_soon:
        print("\nSLA WARNINGS - DUE SOON")
        for ticket in due_soon:
            print(f"Ticket #{ticket['id']} | {ticket['title']} | Due: {ticket['due_at']}")


def analytics():
    tickets = load_data(TICKETS_FILE)

    if not tickets:
        print("No ticket data available.")
        return

    resolved = [t for t in tickets if t["status"] == "resolved" and t.get("resolved_at")]

    print("\nSERVICE ANALYTICS")
    print("=" * 55)
    print(f"Total Tickets Created: {len(tickets)}")
    print(f"Resolved Tickets: {len(resolved)}")

    if resolved:
        resolution_times = []
        for ticket in resolved:
            created = parse_time(ticket["created_at"])
            resolved_at = parse_time(ticket["resolved_at"])
            hours = (resolved_at - created).total_seconds() / 3600
            resolution_times.append(hours)

        average_hours = sum(resolution_times) / len(resolution_times)
        print(f"Average Resolution Time: {average_hours:.2f} hours")
    else:
        print("Average Resolution Time: No resolved tickets yet")

    priorities = ["critical", "high", "medium", "low"]
    most_common_priority = max(priorities, key=lambda p: len([t for t in tickets if t["priority"] == p]))
    print(f"Most Common Priority: {most_common_priority.title()}")
    print("=" * 55)


def export_ticket_report():
    tickets = load_data(TICKETS_FILE)

    if not tickets:
        print("No tickets to export.")
        return

    report_file = REPORTS_DIR / "ticket_report.csv"

    fieldnames = [
        "id", "title", "description", "priority", "status",
        "assigned_to", "created_at", "due_at", "resolved_at"
    ]

    with open(report_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()

        for ticket in tickets:
            writer.writerow({field: ticket.get(field) for field in fieldnames})

    add_audit_log("Report Exported", "Ticket report exported to CSV.")
    print(f"Report exported to {report_file}")


def view_audit_log():
    logs = load_data(AUDIT_FILE)

    if not logs:
        print("No audit logs found.")
        return

    for log in logs:
        print("-" * 40)
        print(f"Time: {log['timestamp']}")
        print(f"Action: {log['action']}")
        print(f"Details: {log['details']}")


def main_menu():
    setup_files()

    while True:
        print("\nSERVICE OPERATIONS PLATFORM")
        print("1. Create ticket")
        print("2. View tickets")
        print("3. Search/filter tickets")
        print("4. Update ticket status")
        print("5. Assign ticket")
        print("6. View ticket history")
        print("7. Add employee")
        print("8. View employees")
        print("9. Employee workload")
        print("10. Add asset")
        print("11. View assets")
        print("12. Dashboard")
        print("13. Analytics")
        print("14. Export ticket report")
        print("15. View audit log")
        print("16. Exit")

        choice = input("Choose an option: ").strip()

        if choice == "1":
            create_ticket()
        elif choice == "2":
            view_tickets()
        elif choice == "3":
            search_tickets()
        elif choice == "4":
            update_ticket_status()
        elif choice == "5":
            assign_ticket()
        elif choice == "6":
            view_ticket_history()
        elif choice == "7":
            add_employee()
        elif choice == "8":
            view_employees()
        elif choice == "9":
            employee_workload()
        elif choice == "10":
            add_asset()
        elif choice == "11":
            view_assets()
        elif choice == "12":
            dashboard()
        elif choice == "13":
            analytics()
        elif choice == "14":
            export_ticket_report()
        elif choice == "15":
            view_audit_log()
        elif choice == "16":
            print("Goodbye.")
            break
        else:
            print("Invalid option. Try again.")


if __name__ == "__main__":
    main_menu()
