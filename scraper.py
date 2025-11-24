"""
FCCU Course Seat Monitor - Web Scraper Module

This module handles all web scraping operations using Playwright.
It interacts with the FCCU course catalog system to fetch course data
and check seat availability.
"""

import time
import logging
from typing import List, Dict, Optional, Tuple
from playwright.sync_api import sync_playwright, Page, Browser, TimeoutError as PlaywrightTimeoutError
from bs4 import BeautifulSoup

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Target URL
FCCU_CATALOG_URL = "https://mysis-fccollege.empower-xl.com/fusebox.cfm?fuseaction=CourseCatalog&rpt=1"

# Timeout settings (in milliseconds)
PAGE_LOAD_TIMEOUT = 30000
NAVIGATION_TIMEOUT = 15000


class FCCUScraper:
    """
    Handles web scraping operations for FCCU course catalog.

    IMPORTANT: This class uses synchronous Playwright. If the table structure changes,
    you may need to adjust the CSS selectors or column indices.

    Current assumptions based on visual inspection:
    - Course table has standard HTML structure
    - Column 1: Course Code (e.g., "BUSN 250 A")
    - Column 2: Course Name
    - Second-to-last column: Total Capacity
    - Last column: Seats Available (THIS IS THE CRITICAL FIELD)

    If the layout changes, modify the SEATS_COLUMN_INDEX constant below.
    """

    # CONFIGURATION: Adjust these if the table structure changes
    SEATS_COLUMN_INDEX = -1  # Last column (use -2 for second-to-last, etc.)
    COURSE_CODE_COLUMN_INDEX = 0  # First column
    COURSE_NAME_COLUMN_INDEX = 1  # Second column

    def __init__(self, headless: bool = True):
        """
        Initialize the scraper.

        Args:
            headless: Run browser in headless mode (no GUI)
        """
        self.headless = headless
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None

    def __enter__(self):
        """Context manager entry - starts the browser."""
        self.start_browser()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - closes the browser."""
        self.close_browser()

    def start_browser(self):
        """Start the Playwright browser instance."""
        try:
            self.playwright = sync_playwright().start()
            self.browser = self.playwright.chromium.launch(headless=self.headless)
            self.page = self.browser.new_page()
            self.page.set_default_timeout(PAGE_LOAD_TIMEOUT)
            logger.info("Browser started successfully")
        except Exception as e:
            logger.error(f"Failed to start browser: {e}")
            raise

    def close_browser(self):
        """Close the browser and cleanup resources."""
        try:
            if self.page:
                self.page.close()
            if self.browser:
                self.browser.close()
            if hasattr(self, 'playwright'):
                self.playwright.stop()
            logger.info("Browser closed successfully")
        except Exception as e:
            logger.error(f"Error closing browser: {e}")

    def _navigate_and_select_term(self, term: str) -> bool:
        """
        Navigate to the catalog page and select a term.

        Args:
            term: The term to select (e.g., "2026 Spring")

        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info(f"Navigating to {FCCU_CATALOG_URL}")
            self.page.goto(FCCU_CATALOG_URL, timeout=NAVIGATION_TIMEOUT)

            # Wait for page to load
            time.sleep(2)

            # Find and select the term dropdown
            # The exact selector may need adjustment based on the actual page structure
            # Common patterns: select[name="term"], select#termSelect, etc.

            # Try multiple selector patterns
            term_selectors = [
                'select[name*="term" i]',  # Case-insensitive name containing "term"
                'select[name*="Term" i]',
                'select#term',
                'select#Term',
                'select.term-select',
                'select',  # Fallback to first select
            ]

            term_selected = False
            for selector in term_selectors:
                try:
                    if self.page.query_selector(selector):
                        logger.info(f"Found term selector: {selector}")
                        self.page.select_option(selector, label=term)
                        term_selected = True
                        break
                except Exception as e:
                    logger.debug(f"Selector {selector} failed: {e}")
                    continue

            if not term_selected:
                logger.error("Could not find term selector")
                return False

            # Click the search/submit button
            # Try multiple button patterns
            button_selectors = [
                'input[type="submit"]',
                'button[type="submit"]',
                'input[value*="Search" i]',
                'button:has-text("Search")',
                'input[value*="Go" i]',
            ]

            button_clicked = False
            for selector in button_selectors:
                try:
                    button = self.page.query_selector(selector)
                    if button:
                        logger.info(f"Clicking button: {selector}")
                        button.click()
                        button_clicked = True
                        break
                except Exception as e:
                    logger.debug(f"Button selector {selector} failed: {e}")
                    continue

            if not button_clicked:
                logger.error("Could not find submit button")
                return False

            # Wait for results table to load
            # Try multiple table selectors
            table_selectors = [
                'table',
                'table.courselist',
                'table#results',
                'table[border]',
            ]

            table_found = False
            for selector in table_selectors:
                try:
                    self.page.wait_for_selector(selector, timeout=10000)
                    logger.info(f"Results table loaded: {selector}")
                    table_found = True
                    break
                except:
                    continue

            if not table_found:
                logger.warning("Could not confirm table loaded, proceeding anyway")

            time.sleep(2)  # Additional wait for dynamic content
            return True

        except PlaywrightTimeoutError:
            logger.error("Timeout while loading page")
            return False
        except Exception as e:
            logger.error(f"Error navigating and selecting term: {e}")
            return False

    def fetch_all_courses(self, term: str) -> List[str]:
        """
        Fetch all available courses for a given term.

        Args:
            term: The academic term (e.g., "2026 Spring")

        Returns:
            List of course strings in format: "COURSE_CODE - Course Name"
            Example: ["BUSN 250 A - Indiv & Grp Dynamics", ...]
        """
        try:
            if not self.page:
                self.start_browser()

            # Navigate and select term
            if not self._navigate_and_select_term(term):
                logger.error("Failed to navigate and select term")
                return []

            # Get page content and parse with BeautifulSoup
            html_content = self.page.content()
            soup = BeautifulSoup(html_content, 'html.parser')

            # Find all tables (the results might be in any table)
            tables = soup.find_all('table')

            if not tables:
                logger.warning("No tables found on page")
                return []

            courses = []

            # Try to find the correct table with course data
            for table in tables:
                rows = table.find_all('tr')

                # Skip tables with too few rows (likely headers or other content)
                if len(rows) < 2:
                    continue

                # Check if this looks like a course table by examining first data row
                for row in rows[1:]:  # Skip header row
                    cells = row.find_all(['td', 'th'])

                    if len(cells) < 3:  # Need at least code, name, and some other columns
                        continue

                    try:
                        course_code = cells[self.COURSE_CODE_COLUMN_INDEX].get_text(strip=True)
                        course_name = cells[self.COURSE_NAME_COLUMN_INDEX].get_text(strip=True)

                        # Basic validation: course code should have letters and numbers
                        if course_code and course_name and any(c.isalpha() for c in course_code) and any(c.isdigit() for c in course_code):
                            course_string = f"{course_code} - {course_name}"
                            if course_string not in courses:  # Avoid duplicates
                                courses.append(course_string)
                    except (IndexError, AttributeError) as e:
                        # This row doesn't match expected format, skip it
                        continue

            logger.info(f"Found {len(courses)} courses for term {term}")
            return sorted(courses)  # Return alphabetically sorted

        except Exception as e:
            logger.error(f"Error fetching courses: {e}")
            return []

    def check_availability(self, course_codes: List[str], term: str) -> Dict[str, Optional[int]]:
        """
        Check seat availability for specific courses.

        Args:
            course_codes: List of course codes to check (e.g., ["BUSN 250 A", "CSCS 100 A"])
            term: The academic term

        Returns:
            Dictionary mapping course_code to seats_available (int) or None if not found
            Example: {"BUSN 250 A": 5, "CSCS 100 A": 0}
        """
        try:
            if not self.page:
                self.start_browser()

            # Navigate and select term
            if not self._navigate_and_select_term(term):
                logger.error("Failed to navigate and select term")
                return {code: None for code in course_codes}

            # Get page content and parse
            html_content = self.page.content()
            soup = BeautifulSoup(html_content, 'html.parser')

            # Results dictionary
            availability = {code: None for code in course_codes}

            # Find all tables
            tables = soup.find_all('table')

            for table in tables:
                rows = table.find_all('tr')

                for row in rows[1:]:  # Skip header
                    cells = row.find_all(['td', 'th'])

                    if len(cells) < 3:
                        continue

                    try:
                        course_code = cells[self.COURSE_CODE_COLUMN_INDEX].get_text(strip=True)

                        # Check if this row matches any of our target courses
                        if course_code in course_codes:
                            # Extract seats available from the last column (or configured column)
                            seats_cell = cells[self.SEATS_COLUMN_INDEX]
                            seats_text = seats_cell.get_text(strip=True)

                            # Try to convert to integer
                            try:
                                seats_available = int(seats_text)
                                availability[course_code] = seats_available
                                logger.info(f"{course_code}: {seats_available} seats available")
                            except ValueError:
                                logger.warning(f"Could not parse seats for {course_code}: '{seats_text}'")
                                availability[course_code] = None

                    except (IndexError, AttributeError) as e:
                        continue

            return availability

        except Exception as e:
            logger.error(f"Error checking availability: {e}")
            return {code: None for code in course_codes}

    def get_available_terms(self) -> List[str]:
        """
        Fetch the list of available terms from the dropdown.

        Returns:
            List of term strings (e.g., ["2026 Spring", "2025 Fall", ...])
        """
        try:
            if not self.page:
                self.start_browser()

            logger.info(f"Navigating to {FCCU_CATALOG_URL}")
            self.page.goto(FCCU_CATALOG_URL, timeout=NAVIGATION_TIMEOUT)
            time.sleep(2)

            # Get page content
            html_content = self.page.content()
            soup = BeautifulSoup(html_content, 'html.parser')

            # Find the term select dropdown
            term_selectors = [
                'select[name*="term" i]',
                'select[name*="Term" i]',
                'select#term',
                'select#Term',
                'select',
            ]

            for selector in term_selectors:
                select = soup.select_one(selector)
                if select:
                    options = select.find_all('option')
                    terms = [opt.get_text(strip=True) for opt in options if opt.get_text(strip=True)]

                    if terms:
                        logger.info(f"Found {len(terms)} terms")
                        return terms

            logger.warning("Could not find term dropdown")
            return []

        except Exception as e:
            logger.error(f"Error fetching terms: {e}")
            return []


def test_scraper():
    """
    Test function to verify scraper functionality.
    Run this to test the scraper before deploying.
    """
    print("=" * 60)
    print("FCCU Course Scraper - Test Mode")
    print("=" * 60)

    try:
        with FCCUScraper(headless=False) as scraper:
            print("\n1. Fetching available terms...")
            terms = scraper.get_available_terms()
            print(f"   Found {len(terms)} terms:")
            for term in terms[:5]:  # Show first 5
                print(f"   - {term}")

            if terms:
                test_term = terms[0]
                print(f"\n2. Fetching courses for term: {test_term}")
                courses = scraper.fetch_all_courses(test_term)
                print(f"   Found {len(courses)} courses:")
                for course in courses[:10]:  # Show first 10
                    print(f"   - {course}")

                if len(courses) >= 2:
                    # Extract course codes from first 2 courses
                    test_codes = [c.split(' - ')[0] for c in courses[:2]]
                    print(f"\n3. Checking availability for: {test_codes}")
                    availability = scraper.check_availability(test_codes, test_term)
                    for code, seats in availability.items():
                        print(f"   - {code}: {seats} seats")

        print("\n" + "=" * 60)
        print("Test completed successfully!")
        print("=" * 60)

    except Exception as e:
        print(f"\nError during test: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # Run test when script is executed directly
    test_scraper()
