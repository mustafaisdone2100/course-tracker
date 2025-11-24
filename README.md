# 🎓 FCCU Course Seat Monitor

A comprehensive web application built with Streamlit that monitors course seat availability at Forman Christian College University (FCCU) and sends email notifications when seats become available.

## 📋 Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [Troubleshooting](#troubleshooting)
- [Advanced Configuration](#advanced-configuration)
- [Contributing](#contributing)
- [License](#license)

## ✨ Features

- **Real-time Monitoring**: Continuously checks course availability at configurable intervals
- **Email Notifications**: Instant email alerts when seats become available
- **User-Friendly Interface**: Clean Streamlit web interface for easy subscription management
- **Multi-Course Support**: Monitor up to 3 courses per subscription
- **Background Processing**: Non-blocking background thread for continuous monitoring
- **Database Tracking**: SQLite database for subscription and notification history
- **Automatic Deactivation**: Subscriptions auto-deactivate after successful notification
- **Term-Based Filtering**: Support for multiple academic terms

## 🏗️ Architecture

The application consists of four main modules:

### 1. **scraper.py** - Web Scraping Engine
- Uses Playwright (Chromium) for reliable web scraping
- Handles ColdFusion form submissions
- Parses HTML tables to extract course data
- Supports both headless and visible browser modes

### 2. **utils.py** - Core Utilities
- **DatabaseManager**: SQLite operations for subscriptions and notifications
- **EmailNotifier**: SMTP email delivery with HTML templates

### 3. **app.py** - Streamlit Web Interface
- Interactive UI for creating subscriptions
- Background monitoring thread
- Subscription management dashboard

### 4. **config.py** - Configuration Management
- Environment variable loading
- Configuration validation
- Centralized settings

## 🚀 Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- Internet connection

### Step 1: Clone or Download

```bash
cd course-tracker
```

### Step 2: Create Virtual Environment (Recommended)

```bash
# Create virtual environment
python -m venv venv

# Activate it
# On Linux/Mac:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Install Playwright Browsers

Playwright requires browser binaries to be installed:

```bash
playwright install chromium
```

This downloads the Chromium browser (~150MB).

## ⚙️ Configuration

### Step 1: Create Environment File

Copy the example environment file:

```bash
cp .env.example .env
```

### Step 2: Configure Email (REQUIRED)

Edit `.env` and add your email credentials:

```env
# For Gmail
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SENDER_EMAIL=your-email@gmail.com
SENDER_NAME=FCCU Course Monitor
```

#### 📧 Gmail Setup (Recommended)

If using Gmail, you **must** use an "App Password" instead of your regular password:

1. Go to your Google Account: https://myaccount.google.com/
2. Select **Security**
3. Under "Signing in to Google," select **2-Step Verification** (enable if not already enabled)
4. At the bottom, select **App passwords**
5. Select **Mail** and **Other (Custom name)**
6. Enter "FCCU Monitor" and click **Generate**
7. Copy the 16-character password and use it as `SMTP_PASSWORD` in your `.env` file

#### 📧 Other Email Providers

For other email providers, use their SMTP settings:

**Outlook/Hotmail:**
```env
SMTP_SERVER=smtp-mail.outlook.com
SMTP_PORT=587
```

**Yahoo:**
```env
SMTP_SERVER=smtp.mail.yahoo.com
SMTP_PORT=587
```

### Step 3: Optional Settings

You can customize these settings in `.env`:

```env
# Check every 10 minutes (600 seconds)
CHECK_INTERVAL_SECONDS=600

# Maximum courses per subscription
MAX_COURSES=3

# Enable/disable notifications
ENABLE_NOTIFICATIONS=true

# Browser visibility (set to false for debugging)
BROWSER_HEADLESS=true
```

## 📖 Usage

### Starting the Application

```bash
streamlit run app.py
```

The application will open in your default browser at `http://localhost:8501`

### Creating a Subscription

1. **Select Term**: Choose the academic term (e.g., "2026 Spring")
2. **Load Courses**: Click "Load Courses" to fetch all available courses
3. **Select Courses**: Search and select up to 3 courses
4. **Enter Email**: Provide your email address for notifications
5. **Start Monitor**: Click "Start Monitor" to activate subscription

### Managing Subscriptions

Navigate to the **"My Subscriptions"** tab:

1. Enter your email address
2. View all your active and inactive subscriptions
3. Stop monitoring by clicking "Stop Monitoring" on active subscriptions

### Background Monitoring

The application runs a background thread that:

1. Checks all active subscriptions every 10 minutes (configurable)
2. Scrapes the FCCU course catalog
3. Compares seat availability
4. Sends email notifications when seats are found
5. Automatically deactivates subscriptions after notification

## 📁 Project Structure

```
course-tracker/
│
├── app.py                 # Main Streamlit application
├── scraper.py             # Playwright web scraper
├── utils.py               # Database and email utilities
├── config.py              # Configuration management
│
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variable template
├── .env                  # Your configuration (create this)
├── .gitignore            # Git ignore rules
│
├── course_monitor.db     # SQLite database (auto-created)
└── README.md             # This file
```

## 🔧 Troubleshooting

### Issue: Email notifications not working

**Solution:**
1. Verify SMTP credentials in `.env`
2. For Gmail, ensure you're using an App Password, not your regular password
3. Check that 2-Step Verification is enabled for Gmail
4. Test email configuration by running:
   ```bash
   python -c "from utils import EmailNotifier; from config import EMAIL_CONFIG; EmailNotifier(**EMAIL_CONFIG).send_test_email('your-email@gmail.com')"
   ```

### Issue: Scraper not finding courses

**Solution:**
1. The website structure may have changed
2. Check if the website is accessible: https://mysis-fccollege.empower-xl.com/fusebox.cfm?fuseaction=CourseCatalog&rpt=1
3. Run the scraper test in non-headless mode to see what's happening:
   ```bash
   python scraper.py
   ```
4. If the table structure changed, you may need to adjust column indices in `scraper.py`

### Issue: "Seats Available" column is wrong

**Solution:**

The scraper assumes the **last column** contains seat availability. If this changes:

1. Open `scraper.py`
2. Find the `FCCUScraper` class
3. Adjust the `SEATS_COLUMN_INDEX` constant:

```python
class FCCUScraper:
    # Change from -1 (last column) to -2 (second-to-last)
    SEATS_COLUMN_INDEX = -2  # Adjust this value
    COURSE_CODE_COLUMN_INDEX = 0
    COURSE_NAME_COLUMN_INDEX = 1
```

**Column Index Reference:**
- `0` = First column
- `1` = Second column
- `-1` = Last column
- `-2` = Second-to-last column
- `-3` = Third-to-last column

### Issue: Playwright browser not found

**Solution:**
```bash
playwright install chromium
```

### Issue: Application crashes or freezes

**Solution:**
1. Check logs for error messages
2. Increase `PAGE_LOAD_TIMEOUT` in `scraper.py` if you have slow internet
3. Restart the application
4. Check database integrity:
   ```bash
   sqlite3 course_monitor.db "SELECT * FROM subscriptions;"
   ```

### Issue: Background monitor not running

**Solution:**
1. Click "Start Monitor" button in the sidebar
2. Check sidebar status - should show "🟢 Monitor Running"
3. Restart the application if needed

## 🔬 Advanced Configuration

### Testing Individual Components

#### Test Scraper
```bash
python scraper.py
```

This will:
- Fetch available terms
- Fetch courses for the first term
- Check availability for the first 2 courses

#### Test Database
```bash
python utils.py
```

This will:
- Create test subscriptions
- Fetch and display them
- Test database operations

#### Test Configuration
```bash
python config.py
```

This will display your current configuration settings.

### Custom Check Intervals

For faster checking (use responsibly to avoid overloading the server):

```env
# Check every 5 minutes
CHECK_INTERVAL_SECONDS=300

# Check every 30 minutes
CHECK_INTERVAL_SECONDS=1800
```

### Running in Production

For production deployment (e.g., on a server), consider:

1. **Using a process manager** like `supervisor` or `systemd`
2. **Setting up logging** to file instead of console
3. **Using environment-specific `.env` files**
4. **Running on a persistent server** (not your local machine)

Example systemd service (`/etc/systemd/system/fccu-monitor.service`):

```ini
[Unit]
Description=FCCU Course Seat Monitor
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/course-tracker
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/streamlit run app.py --server.port 8501
Restart=always

[Install]
WantedBy=multi-user.target
```

### Database Backup

The subscription data is stored in `course_monitor.db`. To backup:

```bash
# Create backup
cp course_monitor.db course_monitor_backup.db

# Or use SQLite dump
sqlite3 course_monitor.db .dump > backup.sql
```

### Logging Configuration

To enable debug logging, edit `.env`:

```env
LOG_LEVEL=DEBUG
```

This will show detailed information about scraping operations.

## 🛡️ Security Considerations

1. **Never commit `.env` file** - It contains sensitive credentials
2. **Use App Passwords** - Don't use your main email password
3. **Limit access** - Don't expose the application to the public internet
4. **Regular updates** - Keep dependencies updated for security patches
5. **Database security** - The SQLite database contains email addresses

## 🤝 Contributing

Contributions are welcome! Here are some ideas:

- Add support for SMS notifications (Twilio)
- Create a mobile-responsive design
- Add data visualization for seat availability trends
- Support for multiple notification channels (Discord, Slack, etc.)
- Add unit tests
- Improve error handling and retry logic

## 📄 License

This project is provided as-is for educational purposes. Please use responsibly and in accordance with FCCU's terms of service.

## 🙏 Acknowledgments

- Built with [Streamlit](https://streamlit.io/)
- Web scraping powered by [Playwright](https://playwright.dev/)
- Email functionality via Python's `smtplib`

## 📞 Support

If you encounter issues:

1. Check the [Troubleshooting](#troubleshooting) section
2. Review the logs for error messages
3. Test individual components using the test scripts
4. Ensure your `.env` file is properly configured

## 🔮 Future Enhancements

- [ ] Multiple notification channels (SMS, Discord, Telegram)
- [ ] Course availability history graphs
- [ ] Mobile app
- [ ] Seat prediction using ML
- [ ] Multi-university support
- [ ] Chrome extension
- [ ] Notification scheduling (e.g., only during business hours)
- [ ] Webhook support for custom integrations

---

**Happy Course Hunting! 🎓**
