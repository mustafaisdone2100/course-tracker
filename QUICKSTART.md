# 🚀 Quick Start Guide

Get up and running in 5 minutes!

## Prerequisites
- Python 3.8+
- Internet connection
- Gmail account (or other email with SMTP)

## Setup Steps

### 1️⃣ Install Dependencies

**Option A: Using the setup script (Linux/Mac)**
```bash
./setup.sh
```

**Option B: Manual installation**
```bash
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install packages
pip install -r requirements.txt

# Install browser
playwright install chromium
```

### 2️⃣ Configure Email

Create `.env` file from template:
```bash
cp .env.example .env
```

Edit `.env` and set your email credentials:
```env
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SENDER_EMAIL=your-email@gmail.com
```

**🔑 Get Gmail App Password:**
1. Visit: https://myaccount.google.com/apppasswords
2. Create new app password
3. Copy the 16-character password
4. Paste it as `SMTP_PASSWORD` in `.env`

### 3️⃣ Run the Application

```bash
streamlit run app.py
```

Opens automatically at: http://localhost:8501

### 4️⃣ Create Your First Subscription

1. **Select Term** → Choose "2026 Spring" (or current term)
2. **Load Courses** → Click button to fetch all courses
3. **Select Courses** → Pick up to 3 courses you want to monitor
4. **Enter Email** → Your notification email
5. **Start Monitor** → Click to activate!

## ✅ You're Done!

The app will now:
- ✅ Check every 10 minutes for seat availability
- ✅ Send you an email when a seat opens up
- ✅ Auto-stop monitoring after notification

## 🆘 Common Issues

### "Email notifications not configured"
→ Check your `.env` file has correct SMTP credentials

### "Could not fetch terms"
→ Check internet connection and website access

### "Import errors"
→ Run: `pip install -r requirements.txt`

### "Browser not found"
→ Run: `playwright install chromium`

## 📚 Need More Help?

See the full [README.md](README.md) for:
- Detailed troubleshooting
- Advanced configuration
- Architecture overview
- Production deployment

## 💡 Pro Tips

1. **Test your email** before creating subscriptions:
   ```bash
   python -c "from utils import EmailNotifier; from config import EMAIL_CONFIG; EmailNotifier(**EMAIL_CONFIG).send_test_email('your-email@gmail.com')"
   ```

2. **Test the scraper** to verify it can access FCCU:
   ```bash
   python scraper.py
   ```

3. **Check your subscriptions** in the "My Subscriptions" tab

4. **Adjust check interval** in `.env`:
   ```env
   CHECK_INTERVAL_SECONDS=300  # Check every 5 minutes
   ```

## 🎓 Happy Course Hunting!

Questions? Check README.md or the code comments.
