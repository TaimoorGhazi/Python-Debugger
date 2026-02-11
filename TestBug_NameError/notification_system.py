"""
User Notification System

Processes user events and sends notifications based on
event type and user preferences.
"""


def get_notification_channel(user_prefs, event_type):
    """Determine the notification channel based on user preferences and event type."""
    if event_type == "critical":
        channel = "sms"
    elif event_type == "warning":
        if user_prefs.get("sms_enabled"):
            channel = "sms"
        # BUG: If sms_enabled is False, 'channel' is never assigned
        # but is returned below -> NameError
    elif event_type == "info":
        channel = "email"

    # BUG: If event_type is something unexpected (e.g. "warning" with sms_enabled=False),
    # 'channel' was never assigned, causing NameError
    return channel


def format_message(event):
    """Format an event into a notification message."""
    severity = event.get("type", "info").upper()
    source = event.get("source", "system")
    message = event.get("message", "No details")
    timestamp = event.get("timestamp", "unknown")
    return f"[{severity}] {source} @ {timestamp}: {message}"


def should_notify(user_prefs, event):
    """Check if a notification should be sent based on user preferences."""
    event_type = event.get("type", "info")
    if event_type == "critical":
        return True
    if event_type == "warning" and user_prefs.get("warnings_enabled", True):
        return True
    if event_type == "info" and user_prefs.get("info_enabled", False):
        return True
    return False


def send_notification(channel, message, recipient):
    """Simulate sending a notification."""
    print(f"Sending via {channel} to {recipient}: {message}")
    return {"status": "sent", "channel": channel, "recipient": recipient}


def process_event(event, user_prefs):
    """Process a single event and send notification if needed."""
    if not should_notify(user_prefs, event):
        return {"status": "skipped", "reason": "user preferences"}

    event_type = event.get("type", "info")
    channel = get_notification_channel(user_prefs, event_type)
    message = format_message(event)
    recipient = user_prefs.get("email", "unknown@example.com")

    result = send_notification(channel, message, recipient)
    return result


def process_all_events(events, user_prefs):
    """Process a list of events and return results."""
    results = []
    for event in events:
        result = process_event(event, user_prefs)
        results.append(result)
    return results


def main():
    user_prefs = {
        "email": "alice@example.com",
        "sms_enabled": False,
        "warnings_enabled": True,
        "info_enabled": True,
    }

    events = [
        {"type": "info", "source": "auth", "message": "User logged in", "timestamp": "2024-01-15 10:00"},
        {"type": "warning", "source": "disk", "message": "Disk usage at 85%", "timestamp": "2024-01-15 10:05"},
        {"type": "critical", "source": "db", "message": "Connection pool exhausted", "timestamp": "2024-01-15 10:10"},
    ]

    print("Processing notifications...")
    results = process_all_events(events, user_prefs)
    for i, r in enumerate(results):
        print(f"  Event {i+1}: {r['status']}")
    print("Done.")


if __name__ == "__main__":
    main()
