"""
FCCU Course Seat Monitor - Utilities Module

This module provides database management and email notification functionality.
"""

import sqlite3
import json
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import os
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database file path
DB_PATH = Path(__file__).parent / "course_monitor.db"


class DatabaseManager:
    """
    Manages subscription data using SQLite.

    Schema:
    - subscriptions table:
        - id (INTEGER PRIMARY KEY)
        - email (TEXT)
        - term (TEXT)
        - courses (TEXT) - JSON array of course codes
        - created_at (TEXT)
        - is_active (INTEGER) - 1 for active, 0 for inactive
        - last_checked (TEXT)
    """

    def __init__(self, db_path: str = None):
        """
        Initialize database manager.

        Args:
            db_path: Path to SQLite database file (defaults to course_monitor.db)
        """
        self.db_path = db_path or DB_PATH
        self.init_database()

    def init_database(self):
        """Create database tables if they don't exist."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Create subscriptions table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS subscriptions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        email TEXT NOT NULL,
                        term TEXT NOT NULL,
                        courses TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        is_active INTEGER DEFAULT 1,
                        last_checked TEXT
                    )
                """)

                # Create notifications history table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS notifications (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        subscription_id INTEGER,
                        course_code TEXT NOT NULL,
                        seats_available INTEGER,
                        sent_at TEXT NOT NULL,
                        FOREIGN KEY (subscription_id) REFERENCES subscriptions(id)
                    )
                """)

                conn.commit()
                logger.info("Database initialized successfully")

        except sqlite3.Error as e:
            logger.error(f"Database initialization error: {e}")
            raise

    def add_subscription(self, email: str, term: str, courses: List[str]) -> int:
        """
        Add a new course monitoring subscription.

        Args:
            email: User's email address
            term: Academic term (e.g., "2026 Spring")
            courses: List of course codes (max 3)

        Returns:
            Subscription ID

        Raises:
            ValueError: If more than 3 courses are provided
        """
        if len(courses) > 3:
            raise ValueError("Maximum 3 courses allowed per subscription")

        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Convert courses list to JSON string
                courses_json = json.dumps(courses)
                created_at = datetime.now().isoformat()

                cursor.execute("""
                    INSERT INTO subscriptions (email, term, courses, created_at, is_active)
                    VALUES (?, ?, ?, ?, 1)
                """, (email, term, courses_json, created_at))

                subscription_id = cursor.lastrowid
                conn.commit()

                logger.info(f"Added subscription {subscription_id} for {email}")
                return subscription_id

        except sqlite3.Error as e:
            logger.error(f"Error adding subscription: {e}")
            raise

    def get_active_subscriptions(self) -> List[Dict]:
        """
        Get all active subscriptions.

        Returns:
            List of subscription dictionaries with keys:
            - id, email, term, courses (as list), created_at, last_checked
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                cursor.execute("""
                    SELECT id, email, term, courses, created_at, last_checked
                    FROM subscriptions
                    WHERE is_active = 1
                """)

                rows = cursor.fetchall()

                subscriptions = []
                for row in rows:
                    sub = {
                        'id': row[0],
                        'email': row[1],
                        'term': row[2],
                        'courses': json.loads(row[3]),
                        'created_at': row[4],
                        'last_checked': row[5]
                    }
                    subscriptions.append(sub)

                return subscriptions

        except sqlite3.Error as e:
            logger.error(f"Error fetching subscriptions: {e}")
            return []

    def update_last_checked(self, subscription_id: int):
        """
        Update the last_checked timestamp for a subscription.

        Args:
            subscription_id: The subscription ID
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                now = datetime.now().isoformat()

                cursor.execute("""
                    UPDATE subscriptions
                    SET last_checked = ?
                    WHERE id = ?
                """, (now, subscription_id))

                conn.commit()

        except sqlite3.Error as e:
            logger.error(f"Error updating last_checked: {e}")

    def deactivate_subscription(self, subscription_id: int):
        """
        Deactivate a subscription (mark as inactive).

        Args:
            subscription_id: The subscription ID
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                cursor.execute("""
                    UPDATE subscriptions
                    SET is_active = 0
                    WHERE id = ?
                """, (subscription_id,))

                conn.commit()
                logger.info(f"Deactivated subscription {subscription_id}")

        except sqlite3.Error as e:
            logger.error(f"Error deactivating subscription: {e}")

    def log_notification(self, subscription_id: int, course_code: str, seats_available: int):
        """
        Log a sent notification to the database.

        Args:
            subscription_id: The subscription ID
            course_code: The course code
            seats_available: Number of seats that were available
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                sent_at = datetime.now().isoformat()

                cursor.execute("""
                    INSERT INTO notifications (subscription_id, course_code, seats_available, sent_at)
                    VALUES (?, ?, ?, ?)
                """, (subscription_id, course_code, seats_available, sent_at))

                conn.commit()

        except sqlite3.Error as e:
            logger.error(f"Error logging notification: {e}")

    def get_subscription_by_email(self, email: str) -> List[Dict]:
        """
        Get all subscriptions for a specific email.

        Args:
            email: User's email address

        Returns:
            List of subscription dictionaries
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                cursor.execute("""
                    SELECT id, email, term, courses, created_at, is_active, last_checked
                    FROM subscriptions
                    WHERE email = ?
                    ORDER BY created_at DESC
                """, (email,))

                rows = cursor.fetchall()

                subscriptions = []
                for row in rows:
                    sub = {
                        'id': row[0],
                        'email': row[1],
                        'term': row[2],
                        'courses': json.loads(row[3]),
                        'created_at': row[4],
                        'is_active': bool(row[5]),
                        'last_checked': row[6]
                    }
                    subscriptions.append(sub)

                return subscriptions

        except sqlite3.Error as e:
            logger.error(f"Error fetching subscriptions by email: {e}")
            return []


class EmailNotifier:
    """
    Handles email notifications using SMTP.

    Configuration via environment variables:
    - SMTP_SERVER: SMTP server address (default: smtp.gmail.com)
    - SMTP_PORT: SMTP port (default: 587)
    - SMTP_USERNAME: SMTP username/email
    - SMTP_PASSWORD: SMTP password or app-specific password
    - SENDER_EMAIL: Sender email address
    - SENDER_NAME: Sender name (default: FCCU Course Monitor)
    """

    def __init__(
        self,
        smtp_server: str = None,
        smtp_port: int = None,
        smtp_username: str = None,
        smtp_password: str = None,
        sender_email: str = None,
        sender_name: str = None
    ):
        """
        Initialize email notifier.

        Args will be read from environment variables if not provided.
        """
        self.smtp_server = smtp_server or os.getenv('SMTP_SERVER', 'smtp.gmail.com')
        self.smtp_port = smtp_port or int(os.getenv('SMTP_PORT', '587'))
        self.smtp_username = smtp_username or os.getenv('SMTP_USERNAME')
        self.smtp_password = smtp_password or os.getenv('SMTP_PASSWORD')
        self.sender_email = sender_email or os.getenv('SENDER_EMAIL', self.smtp_username)
        self.sender_name = sender_name or os.getenv('SENDER_NAME', 'FCCU Course Monitor')

    def send_seat_available_notification(
        self,
        to_email: str,
        course_code: str,
        course_name: str,
        seats_available: int,
        term: str
    ) -> bool:
        """
        Send a notification email when a seat becomes available.

        Args:
            to_email: Recipient email address
            course_code: Course code (e.g., "BUSN 250 A")
            course_name: Course name
            seats_available: Number of available seats
            term: Academic term

        Returns:
            True if email sent successfully, False otherwise
        """
        try:
            # Validate SMTP credentials
            if not self.smtp_username or not self.smtp_password:
                logger.error("SMTP credentials not configured")
                return False

            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f'🎓 Seat Available: {course_code}'
            msg['From'] = f'{self.sender_name} <{self.sender_email}>'
            msg['To'] = to_email

            # Email body (plain text)
            text_body = f"""
FCCU Course Seat Monitor - Alert!

Great news! A seat is now available for your monitored course:

Course Code: {course_code}
Course Name: {course_name}
Term: {term}
Seats Available: {seats_available}

Please visit the FCCU course catalog to register immediately:
https://mysis-fccollege.empower-xl.com/fusebox.cfm?fuseaction=CourseCatalog&rpt=1

Note: Seats fill quickly. We recommend registering as soon as possible.

---
This is an automated message from FCCU Course Seat Monitor.
You are receiving this because you subscribed to monitor {course_code}.
"""

            # Email body (HTML)
            html_body = f"""
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background-color: #2c3e50; color: white; padding: 20px; text-align: center; border-radius: 5px 5px 0 0; }}
        .content {{ background-color: #f9f9f9; padding: 30px; border: 1px solid #ddd; }}
        .course-info {{ background-color: white; padding: 20px; border-left: 4px solid #27ae60; margin: 20px 0; }}
        .course-info h3 {{ margin-top: 0; color: #27ae60; }}
        .button {{ display: inline-block; padding: 12px 24px; background-color: #27ae60; color: white; text-decoration: none; border-radius: 5px; margin: 20px 0; }}
        .footer {{ background-color: #ecf0f1; padding: 15px; text-align: center; font-size: 12px; color: #7f8c8d; border-radius: 0 0 5px 5px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎓 Seat Available!</h1>
        </div>
        <div class="content">
            <p><strong>Great news!</strong> A seat is now available for your monitored course:</p>

            <div class="course-info">
                <h3>{course_code}</h3>
                <p><strong>Course Name:</strong> {course_name}</p>
                <p><strong>Term:</strong> {term}</p>
                <p><strong>Seats Available:</strong> <span style="color: #27ae60; font-size: 18px; font-weight: bold;">{seats_available}</span></p>
            </div>

            <p>Please visit the FCCU course catalog to register immediately:</p>

            <center>
                <a href="https://mysis-fccollege.empower-xl.com/fusebox.cfm?fuseaction=CourseCatalog&rpt=1" class="button">
                    Register Now
                </a>
            </center>

            <p style="color: #e74c3c; font-weight: bold;">⚠️ Note: Seats fill quickly. We recommend registering as soon as possible.</p>
        </div>
        <div class="footer">
            <p>This is an automated message from FCCU Course Seat Monitor.</p>
            <p>You are receiving this because you subscribed to monitor {course_code}.</p>
        </div>
    </div>
</body>
</html>
"""

            # Attach both versions
            part1 = MIMEText(text_body, 'plain')
            part2 = MIMEText(html_body, 'html')
            msg.attach(part1)
            msg.attach(part2)

            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.send_message(msg)

            logger.info(f"Notification sent to {to_email} for course {course_code}")
            return True

        except smtplib.SMTPAuthenticationError:
            logger.error("SMTP authentication failed. Check your credentials.")
            return False
        except smtplib.SMTPException as e:
            logger.error(f"SMTP error: {e}")
            return False
        except Exception as e:
            logger.error(f"Error sending email: {e}")
            return False

    def send_test_email(self, to_email: str) -> bool:
        """
        Send a test email to verify configuration.

        Args:
            to_email: Recipient email address

        Returns:
            True if successful, False otherwise
        """
        try:
            if not self.smtp_username or not self.smtp_password:
                logger.error("SMTP credentials not configured")
                return False

            msg = MIMEText("This is a test email from FCCU Course Seat Monitor. Your email notifications are working correctly!")
            msg['Subject'] = 'Test Email - FCCU Course Monitor'
            msg['From'] = f'{self.sender_name} <{self.sender_email}>'
            msg['To'] = to_email

            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.send_message(msg)

            logger.info(f"Test email sent to {to_email}")
            return True

        except Exception as e:
            logger.error(f"Error sending test email: {e}")
            return False


def test_database():
    """Test database functionality."""
    print("=" * 60)
    print("Testing Database Manager")
    print("=" * 60)

    db = DatabaseManager(db_path="test_monitor.db")

    print("\n1. Adding test subscription...")
    sub_id = db.add_subscription(
        email="test@example.com",
        term="2026 Spring",
        courses=["BUSN 250 A", "CSCS 100 A"]
    )
    print(f"   Created subscription ID: {sub_id}")

    print("\n2. Fetching active subscriptions...")
    subs = db.get_active_subscriptions()
    print(f"   Found {len(subs)} active subscriptions")
    for sub in subs:
        print(f"   - ID {sub['id']}: {sub['email']} monitoring {len(sub['courses'])} courses")

    print("\n3. Updating last_checked...")
    db.update_last_checked(sub_id)
    print("   Updated successfully")

    print("\n4. Logging notification...")
    db.log_notification(sub_id, "BUSN 250 A", 3)
    print("   Logged successfully")

    print("\n5. Deactivating subscription...")
    db.deactivate_subscription(sub_id)
    print("   Deactivated successfully")

    # Cleanup
    os.remove("test_monitor.db")
    print("\n" + "=" * 60)
    print("Database test completed!")
    print("=" * 60)


if __name__ == "__main__":
    # Run database test
    test_database()
