"""
FCCU Course Seat Monitor - Configuration

This module handles application configuration and settings.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Project root directory
PROJECT_ROOT = Path(__file__).parent

# Database configuration
DATABASE_PATH = PROJECT_ROOT / "course_monitor.db"

# Email configuration
EMAIL_CONFIG = {
    'smtp_server': os.getenv('SMTP_SERVER', 'smtp.gmail.com'),
    'smtp_port': int(os.getenv('SMTP_PORT', '587')),
    'smtp_username': os.getenv('SMTP_USERNAME'),
    'smtp_password': os.getenv('SMTP_PASSWORD'),
    'sender_email': os.getenv('SENDER_EMAIL'),
    'sender_name': os.getenv('SENDER_NAME', 'FCCU Course Monitor'),
}

# Scraper configuration
SCRAPER_CONFIG = {
    'headless': os.getenv('BROWSER_HEADLESS', 'true').lower() == 'true',
    'check_interval': int(os.getenv('CHECK_INTERVAL_SECONDS', '600')),  # 10 minutes default
}

# Application settings
APP_CONFIG = {
    'max_courses_per_subscription': int(os.getenv('MAX_COURSES', '3')),
    'enable_notifications': os.getenv('ENABLE_NOTIFICATIONS', 'true').lower() == 'true',
}

# Logging configuration
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')

def validate_email_config() -> bool:
    """
    Validate that email configuration is properly set.

    Returns:
        True if valid, False otherwise
    """
    required_fields = ['smtp_username', 'smtp_password']
    missing = [field for field in required_fields if not EMAIL_CONFIG.get(field)]

    if missing:
        print(f"⚠️  Warning: Missing email configuration: {', '.join(missing)}")
        print("Email notifications will be disabled.")
        return False

    return True

def get_config_summary() -> str:
    """
    Get a summary of current configuration (for debugging).

    Returns:
        Configuration summary string
    """
    return f"""
Configuration Summary:
======================
Database: {DATABASE_PATH}
SMTP Server: {EMAIL_CONFIG['smtp_server']}:{EMAIL_CONFIG['smtp_port']}
SMTP User: {EMAIL_CONFIG['smtp_username'] or 'NOT SET'}
Check Interval: {SCRAPER_CONFIG['check_interval']} seconds
Max Courses: {APP_CONFIG['max_courses_per_subscription']}
Browser Headless: {SCRAPER_CONFIG['headless']}
Notifications Enabled: {APP_CONFIG['enable_notifications']}
"""

if __name__ == "__main__":
    print(get_config_summary())
    print("\nValidating email configuration...")
    if validate_email_config():
        print("✅ Email configuration is valid")
    else:
        print("❌ Email configuration is invalid or incomplete")
