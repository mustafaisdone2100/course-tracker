"""
FCCU Course Seat Monitor - Streamlit Web Application

This is the main application file that provides the user interface
for monitoring course seat availability at FCCU.
"""

import streamlit as st
import time
import threading
import logging
from datetime import datetime
from typing import List, Dict, Optional
import re

from scraper import FCCUScraper
from utils import DatabaseManager, EmailNotifier
from config import (
    EMAIL_CONFIG,
    SCRAPER_CONFIG,
    APP_CONFIG,
    validate_email_config
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize database and email notifier
db = DatabaseManager()
email_notifier = EmailNotifier(**EMAIL_CONFIG)

# Page configuration
st.set_page_config(
    page_title="FCCU Course Seat Monitor",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
    <style>
        .main-header {
            font-size: 2.5rem;
            color: #2c3e50;
            text-align: center;
            margin-bottom: 2rem;
        }
        .info-box {
            padding: 1rem;
            border-radius: 0.5rem;
            background-color: #e8f4f8;
            border-left: 4px solid #3498db;
            margin: 1rem 0;
        }
        .success-box {
            padding: 1rem;
            border-radius: 0.5rem;
            background-color: #d4edda;
            border-left: 4px solid #28a745;
            margin: 1rem 0;
        }
        .warning-box {
            padding: 1rem;
            border-radius: 0.5rem;
            background-color: #fff3cd;
            border-left: 4px solid #ffc107;
            margin: 1rem 0;
        }
        .error-box {
            padding: 1rem;
            border-radius: 0.5rem;
            background-color: #f8d7da;
            border-left: 4px solid #dc3545;
            margin: 1rem 0;
        }
    </style>
""", unsafe_allow_html=True)


def validate_email(email: str) -> bool:
    """
    Validate email address format.

    Args:
        email: Email address to validate

    Returns:
        True if valid, False otherwise
    """
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def parse_course_code(course_string: str) -> str:
    """
    Extract course code from course string.

    Args:
        course_string: String like "BUSN 250 A - Indiv & Grp Dynamics"

    Returns:
        Course code like "BUSN 250 A"
    """
    return course_string.split(' - ')[0].strip()


def parse_course_name(course_string: str) -> str:
    """
    Extract course name from course string.

    Args:
        course_string: String like "BUSN 250 A - Indiv & Grp Dynamics"

    Returns:
        Course name like "Indiv & Grp Dynamics"
    """
    parts = course_string.split(' - ', 1)
    return parts[1].strip() if len(parts) > 1 else "Unknown"


def check_subscriptions_once():
    """
    Check all active subscriptions once.
    This function is called by the background monitor thread.
    """
    try:
        logger.info("Starting subscription check...")

        # Get all active subscriptions
        subscriptions = db.get_active_subscriptions()

        if not subscriptions:
            logger.info("No active subscriptions to check")
            return

        logger.info(f"Checking {len(subscriptions)} active subscriptions")

        # Group subscriptions by term to minimize scraping operations
        term_groups: Dict[str, List[Dict]] = {}
        for sub in subscriptions:
            term = sub['term']
            if term not in term_groups:
                term_groups[term] = []
            term_groups[term].append(sub)

        # Process each term group
        for term, subs in term_groups.items():
            logger.info(f"Checking term: {term}")

            try:
                # Collect all course codes for this term
                all_course_codes = set()
                for sub in subs:
                    all_course_codes.update(sub['courses'])

                # Scrape availability data once for all courses
                with FCCUScraper(headless=SCRAPER_CONFIG['headless']) as scraper:
                    availability = scraper.check_availability(list(all_course_codes), term)

                # Process each subscription
                for sub in subs:
                    sub_id = sub['id']
                    email = sub['email']
                    courses = sub['courses']

                    # Check each course in this subscription
                    for course_code in courses:
                        seats = availability.get(course_code)

                        if seats is not None and seats > 0:
                            # Seat available! Send notification
                            logger.info(f"Seat available for {course_code}: {seats} seats")

                            # Get course name (we'll need to scrape it or store it)
                            course_name = course_code  # Fallback to code

                            # Send email notification
                            if APP_CONFIG['enable_notifications']:
                                success = email_notifier.send_seat_available_notification(
                                    to_email=email,
                                    course_code=course_code,
                                    course_name=course_name,
                                    seats_available=seats,
                                    term=term
                                )

                                if success:
                                    # Log the notification
                                    db.log_notification(sub_id, course_code, seats)

                                    # Deactivate subscription after notification
                                    # (user got their seat, no need to keep checking)
                                    db.deactivate_subscription(sub_id)
                                    logger.info(f"Deactivated subscription {sub_id} after notification")

                    # Update last checked timestamp
                    db.update_last_checked(sub_id)

            except Exception as e:
                logger.error(f"Error checking term {term}: {e}")
                continue

        logger.info("Subscription check completed")

    except Exception as e:
        logger.error(f"Error in check_subscriptions_once: {e}")


def background_monitor():
    """
    Background thread that continuously monitors subscriptions.
    This runs in a separate thread to keep the Streamlit app responsive.
    """
    logger.info("Background monitor started")

    while True:
        try:
            check_subscriptions_once()

            # Sleep for the configured interval
            sleep_time = SCRAPER_CONFIG['check_interval']
            logger.info(f"Sleeping for {sleep_time} seconds until next check")
            time.sleep(sleep_time)

        except Exception as e:
            logger.error(f"Error in background monitor: {e}")
            time.sleep(60)  # Sleep 1 minute on error before retrying


def start_background_monitor():
    """
    Start the background monitoring thread if not already running.
    """
    # Check if monitor is already running
    if 'monitor_running' not in st.session_state:
        st.session_state.monitor_running = False

    if not st.session_state.monitor_running:
        monitor_thread = threading.Thread(target=background_monitor, daemon=True)
        monitor_thread.start()
        st.session_state.monitor_running = True
        logger.info("Background monitor thread started")


def main():
    """Main application function."""

    # Header
    st.markdown('<h1 class="main-header">🎓 FCCU Course Seat Monitor</h1>', unsafe_allow_html=True)

    st.markdown("""
    <div class="info-box">
        <strong>Welcome!</strong> This application monitors FCCU course seats and notifies you via email
        when a seat becomes available in your selected courses.
    </div>
    """, unsafe_allow_html=True)

    # Sidebar for configuration and status
    with st.sidebar:
        st.header("⚙️ Configuration")

        # Check email configuration
        email_configured = validate_email_config()

        if email_configured:
            st.success("✅ Email notifications configured")
        else:
            st.error("❌ Email notifications not configured")
            st.info("Please set SMTP credentials in .env file")

        st.divider()

        st.header("📊 Status")

        # Show active subscriptions count
        active_subs = db.get_active_subscriptions()
        st.metric("Active Subscriptions", len(active_subs))

        # Show check interval
        check_interval_minutes = SCRAPER_CONFIG['check_interval'] // 60
        st.metric("Check Interval", f"{check_interval_minutes} min")

        # Monitor status
        if st.session_state.get('monitor_running', False):
            st.success("🟢 Monitor Running")
        else:
            st.warning("🟡 Monitor Not Started")

        st.divider()

        # Manual check button
        if st.button("🔍 Check Now", use_container_width=True):
            with st.spinner("Checking subscriptions..."):
                check_subscriptions_once()
                st.success("Check completed!")

        # Start monitor button
        if not st.session_state.get('monitor_running', False):
            if st.button("▶️ Start Monitor", use_container_width=True):
                start_background_monitor()
                st.rerun()

    # Main content
    tab1, tab2 = st.tabs(["📝 New Subscription", "📋 My Subscriptions"])

    with tab1:
        st.header("Create New Subscription")

        # Initialize session state for course list
        if 'available_courses' not in st.session_state:
            st.session_state.available_courses = []

        if 'selected_term' not in st.session_state:
            st.session_state.selected_term = None

        # Step 1: Term Selection
        st.subheader("Step 1: Select Term")

        col1, col2 = st.columns([3, 1])

        with col1:
            # Fetch available terms
            if 'available_terms' not in st.session_state:
                with st.spinner("Fetching available terms..."):
                    try:
                        with FCCUScraper(headless=SCRAPER_CONFIG['headless']) as scraper:
                            terms = scraper.get_available_terms()
                            st.session_state.available_terms = terms
                    except Exception as e:
                        st.error(f"Error fetching terms: {e}")
                        st.session_state.available_terms = []

            if st.session_state.available_terms:
                selected_term = st.selectbox(
                    "Choose Academic Term",
                    st.session_state.available_terms,
                    help="Select the term you want to monitor courses for"
                )
                st.session_state.selected_term = selected_term
            else:
                st.error("Could not fetch available terms. Please check your internet connection.")
                st.stop()

        with col2:
            st.write("")  # Spacer
            st.write("")  # Spacer
            if st.button("🔄 Refresh Terms"):
                del st.session_state.available_terms
                st.rerun()

        st.divider()

        # Step 2: Load Courses
        st.subheader("Step 2: Load Courses")

        col1, col2 = st.columns([3, 1])

        with col1:
            st.info(f"Click 'Load Courses' to fetch all available courses for **{st.session_state.selected_term}**")

        with col2:
            if st.button("📚 Load Courses", use_container_width=True):
                with st.spinner(f"Fetching courses for {st.session_state.selected_term}..."):
                    try:
                        with FCCUScraper(headless=SCRAPER_CONFIG['headless']) as scraper:
                            courses = scraper.fetch_all_courses(st.session_state.selected_term)
                            st.session_state.available_courses = courses

                        if courses:
                            st.success(f"✅ Loaded {len(courses)} courses!")
                        else:
                            st.warning("No courses found for this term.")
                    except Exception as e:
                        st.error(f"Error loading courses: {e}")

        st.divider()

        # Step 3: Course Selection
        st.subheader("Step 3: Select Courses")

        if st.session_state.available_courses:
            selected_courses = st.multiselect(
                "Search and select up to 3 courses",
                st.session_state.available_courses,
                help="Type to search for courses. You can select up to 3 courses.",
                max_selections=APP_CONFIG['max_courses_per_subscription']
            )

            if len(selected_courses) > APP_CONFIG['max_courses_per_subscription']:
                st.error(f"⚠️ Maximum {APP_CONFIG['max_courses_per_subscription']} courses allowed per subscription!")
            elif selected_courses:
                st.success(f"✅ Selected {len(selected_courses)} course(s)")

                # Show selected courses
                with st.expander("📋 Selected Courses", expanded=True):
                    for course in selected_courses:
                        st.write(f"• {course}")
        else:
            st.info("👆 Please load courses first by clicking 'Load Courses' button above.")
            selected_courses = []

        st.divider()

        # Step 4: Email Input
        st.subheader("Step 4: Enter Email")

        email = st.text_input(
            "Your Email Address",
            placeholder="student@fccu.edu.pk",
            help="You'll receive notifications at this email address"
        )

        if email and not validate_email(email):
            st.error("⚠️ Please enter a valid email address")

        st.divider()

        # Step 5: Start Monitoring
        st.subheader("Step 5: Start Monitoring")

        if st.button("🚀 Start Monitor", type="primary", use_container_width=True):
            # Validation
            errors = []

            if not st.session_state.selected_term:
                errors.append("Please select a term")

            if not selected_courses:
                errors.append("Please select at least one course")

            if len(selected_courses) > APP_CONFIG['max_courses_per_subscription']:
                errors.append(f"Maximum {APP_CONFIG['max_courses_per_subscription']} courses allowed")

            if not email:
                errors.append("Please enter your email address")
            elif not validate_email(email):
                errors.append("Please enter a valid email address")

            if not email_configured:
                errors.append("Email notifications not configured (check .env file)")

            if errors:
                for error in errors:
                    st.error(f"❌ {error}")
            else:
                # Create subscription
                try:
                    course_codes = [parse_course_code(course) for course in selected_courses]

                    sub_id = db.add_subscription(
                        email=email,
                        term=st.session_state.selected_term,
                        courses=course_codes
                    )

                    st.markdown(f"""
                    <div class="success-box">
                        <h3>✅ Subscription Created Successfully!</h3>
                        <p><strong>Subscription ID:</strong> {sub_id}</p>
                        <p><strong>Email:</strong> {email}</p>
                        <p><strong>Term:</strong> {st.session_state.selected_term}</p>
                        <p><strong>Courses:</strong> {len(course_codes)}</p>
                        <p><strong>Check Interval:</strong> Every {SCRAPER_CONFIG['check_interval'] // 60} minutes</p>
                        <br>
                        <p>You will receive an email notification when a seat becomes available in any of your selected courses.</p>
                    </div>
                    """, unsafe_allow_html=True)

                    # Start background monitor if not running
                    if not st.session_state.get('monitor_running', False):
                        start_background_monitor()
                        st.info("🟢 Background monitor started!")

                    # Clear form
                    st.session_state.available_courses = []

                except Exception as e:
                    st.error(f"Error creating subscription: {e}")

    with tab2:
        st.header("My Subscriptions")

        # Email input to view subscriptions
        lookup_email = st.text_input(
            "Enter your email to view subscriptions",
            key="lookup_email",
            placeholder="student@fccu.edu.pk"
        )

        if lookup_email:
            if validate_email(lookup_email):
                subscriptions = db.get_subscription_by_email(lookup_email)

                if subscriptions:
                    st.success(f"Found {len(subscriptions)} subscription(s)")

                    for sub in subscriptions:
                        status = "🟢 Active" if sub['is_active'] else "🔴 Inactive"
                        created = datetime.fromisoformat(sub['created_at']).strftime("%Y-%m-%d %H:%M")
                        last_checked = sub['last_checked']
                        last_checked_str = datetime.fromisoformat(last_checked).strftime("%Y-%m-%d %H:%M") if last_checked else "Not checked yet"

                        with st.expander(f"Subscription #{sub['id']} - {status}", expanded=sub['is_active']):
                            col1, col2 = st.columns(2)

                            with col1:
                                st.write(f"**Term:** {sub['term']}")
                                st.write(f"**Email:** {sub['email']}")
                                st.write(f"**Created:** {created}")

                            with col2:
                                st.write(f"**Status:** {status}")
                                st.write(f"**Last Checked:** {last_checked_str}")
                                st.write(f"**Courses:** {len(sub['courses'])}")

                            st.write("**Monitored Courses:**")
                            for course in sub['courses']:
                                st.write(f"• {course}")

                            # Deactivate button for active subscriptions
                            if sub['is_active']:
                                if st.button(f"🛑 Stop Monitoring", key=f"deactivate_{sub['id']}"):
                                    db.deactivate_subscription(sub['id'])
                                    st.success("Subscription stopped")
                                    st.rerun()

                else:
                    st.info("No subscriptions found for this email address")
            else:
                st.error("Please enter a valid email address")


if __name__ == "__main__":
    main()
