"""
Change.org Petition Scraper
===========================

Scrapes petition details and comments from Change.org via infinite scroll (comment parsing is best-effort).

USAGE:
    python change_scraper.py "https://www.change.org/p/petition-name"

OUTPUT:
    - Console: Formatted petition details and comments
    - petition_data.json: Full structured data

REQUIREMENTS:
    pip install requests beautifulsoup4 selenium webdriver-manager
"""

import requests
from bs4 import BeautifulSoup
import json
import re
import sys
import time
from datetime import datetime


class ChangeOrgScraper:
    """Scrapes Change.org petitions including all comments."""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        })

    def get_slug(self, url):
        """Extract petition slug from URL."""
        match = re.search(r'/p/([^/?#]+)', url)
        return match.group(1) if match else None

    def get_petition_data(self, url):
        """Fetch and parse petition details from HTML."""
        print(f"[*] Fetching petition page...")
        response = self.session.get(url, timeout=30)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')

        data = {
            'url': url,
            'title': '',
            'signatures': 0,
            'description': '',
            'author': '',
            'author_url': '',
            'target': '',
            'date_created': '',
        }

        # Title
        h1 = soup.find('h1')
        if h1:
            data['title'] = h1.get_text(strip=True)

        # Description
        desc = soup.find(attrs={'data-testid': 'description-html-content'})
        if desc:
            data['description'] = desc.get_text(strip=True)
        else:
            meta = soup.find('meta', {'name': 'description'})
            if meta:
                data['description'] = meta.get('content', '')

        # Signatures
        text = soup.get_text()
        match = re.search(r'([\d,]+)\s*(?:supporters?|have signed|signature)', text, re.I)
        if match:
            data['signatures'] = int(match.group(1).replace(',', ''))

        # Author from LD+JSON
        ld = soup.find('script', type='application/ld+json')
        if ld:
            try:
                ld_data = json.loads(ld.string)
                authors = ld_data.get('author', [])
                if isinstance(authors, list) and authors:
                    data['author'] = authors[0].get('name', '')
                    data['author_url'] = authors[0].get('url', '')
                data['date_created'] = ld_data.get('datePublished', '')
            except:
                pass

        # Target/Decision makers
        dm = soup.find(attrs={'data-testid': 'content-summary-decision-makers'})
        if dm:
            data['target'] = dm.get_text(strip=True).replace('Decision Makers:', '').strip()

        return data

    def get_all_comments(self, url):
        """
        Fetch ALL comments using Selenium with infinite scroll.
        Automatically uses Edge (Windows) or Chrome.
        """
        try:
            from selenium import webdriver
            from selenium.webdriver.common.by import By
        except ImportError:
            print("[!] Selenium not installed. Run: pip install selenium webdriver-manager")
            print("[!] Skipping comments...")
            return []

        print(f"[*] Fetching ALL comments (infinite scroll)...")

        driver = self._start_browser()
        if not driver:
            return []

        comments = []
        slug = self.get_slug(url)
        comments_url = f'https://www.change.org/p/{slug}/c'

        try:
            driver.get(comments_url)
            time.sleep(3)

            # Click "View all comments" button if present
            try:
                buttons = driver.find_elements(By.XPATH, "//button[contains(text(), 'View all')]")
                for btn in buttons:
                    try:
                        btn.click()
                        time.sleep(2)
                    except:
                        pass
            except:
                pass

            # Infinite scroll until no more content
            last_height = driver.execute_script("return document.body.scrollHeight")
            scroll_count = 0
            no_change_count = 0

            print("    Scrolling to load all comments...", end='')

            while no_change_count < 3:  # Stop after 3 consecutive scrolls with no new content
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(1.5)

                new_height = driver.execute_script("return document.body.scrollHeight")
                scroll_count += 1

                if new_height == last_height:
                    no_change_count += 1
                else:
                    no_change_count = 0
                    print(f" {scroll_count}", end='', flush=True)

                last_height = new_height

            print(f" done ({scroll_count} scrolls)")

            # Parse all loaded comments
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            comments = self._extract_comments(soup)

        except Exception as e:
            print(f"[!] Error: {e}")
        finally:
            driver.quit()

        return comments

    def _start_browser(self):
        """Start Edge or Chrome browser in headless mode."""
        from selenium import webdriver

        # Try Edge first (built into Windows)
        try:
            from selenium.webdriver.edge.service import Service
            from selenium.webdriver.edge.options import Options

            options = Options()
            options.add_argument('--headless')
            options.add_argument('--disable-gpu')
            options.add_argument('--no-sandbox')
            options.add_argument('--window-size=1920,1080')
            options.add_argument('--disable-dev-shm-usage')

            # Try with webdriver-manager
            try:
                from webdriver_manager.microsoft import EdgeChromiumDriverManager
                service = Service(EdgeChromiumDriverManager().install())
                driver = webdriver.Edge(service=service, options=options)
                print("    Using Edge browser")
                return driver
            except:
                pass

            # Try without webdriver-manager
            driver = webdriver.Edge(options=options)
            print("    Using Edge browser")
            return driver

        except Exception as e:
            print(f"    Edge not available: {e}")

        # Try Chrome
        try:
            from selenium.webdriver.chrome.service import Service
            from selenium.webdriver.chrome.options import Options

            options = Options()
            options.add_argument('--headless')
            options.add_argument('--disable-gpu')
            options.add_argument('--no-sandbox')
            options.add_argument('--window-size=1920,1080')

            try:
                from webdriver_manager.chrome import ChromeDriverManager
                service = Service(ChromeDriverManager().install())
                driver = webdriver.Chrome(service=service, options=options)
                print("    Using Chrome browser")
                return driver
            except:
                pass

            driver = webdriver.Chrome(options=options)
            print("    Using Chrome browser")
            return driver

        except Exception as e:
            print(f"    Chrome not available: {e}")

        print("[!] No browser available. Install Edge or Chrome.")
        return None

    def _extract_comments(self, soup):
        """Extract individual comments from the page HTML."""
        comments = []

        # Find all comment containers
        containers = soup.find_all(attrs={'data-testid': re.compile('comment', re.I)})

        if containers:
            for c in containers:
                text = c.get_text(strip=True)
                if text:
                    comments.append({'raw': text})

        # If no containers found, get from main content area
        if not comments:
            main = soup.find('main') or soup.body
            if main:
                text = main.get_text()
                if text:
                    comments.append({'raw': text})

        # Parse concatenated comments into individual ones
        return self._parse_comments(comments)

    def _parse_comments(self, raw_list):
        """Split concatenated comment blocks into individual comments."""
        all_comments = []

        # Pattern: time markers like "6 hours ago" or "3 days ago"
        time_pattern = r'(\d+\s*(?:minutes?|hours?|days?|weeks?|months?|years?)\s*ago)'

        for raw in raw_list:
            text = raw.get('raw', '')
            if not text:
                continue

            # Clean "Read more" artifacts
            text = re.sub(r'\.\.\.Read more', '... ', text)
            text = re.sub(r'Read more', ' ', text)

            # Split by time markers
            parts = re.split(time_pattern, text)

            # Process: [text+name, time, text+name, time, ...]
            i = 0
            while i < len(parts) - 1:
                current = parts[i].strip()
                time_ago = parts[i + 1].strip() if i + 1 < len(parts) else ''

                if not current or not time_ago:
                    i += 2
                    continue

                # Extract name from end of current block
                name_match = re.search(r'([A-Z][a-z]+(?:-[A-Z][a-z]+)?(?:\s+[A-Z][a-z]+)?)$', current)
                if name_match:
                    name = name_match.group(1)
                    comment_text = current[:name_match.start()].strip()
                else:
                    name_match = re.search(r'([a-z]{2,})$', current)
                    if name_match:
                        name = name_match.group(1).capitalize()
                        comment_text = current[:name_match.start()].strip()
                    else:
                        name = 'Anonymous'
                        comment_text = current

                # Add text to previous comment
                if comment_text and all_comments:
                    all_comments[-1]['comment'] += ' ' + comment_text

                # Create new comment entry
                all_comments.append({
                    'name': name,
                    'comment': '',
                    'date': time_ago,
                })

                i += 2

            # Last comment's text
            if len(parts) > 0 and all_comments:
                last = parts[-1].strip() if len(parts) % 2 == 1 else ''
                if last:
                    all_comments[-1]['comment'] = last

        # Filter out empty comments
        return [c for c in all_comments if c.get('comment')]

    def scrape(self, url):
        """
        Main scrape function. Gets ALL petition data including ALL comments.
        """
        print("=" * 60)
        print("Change.org Petition Scraper")
        print("=" * 60)

        slug = self.get_slug(url)
        if not slug:
            raise ValueError(f"Invalid URL: {url}")

        print(f"[*] Petition: {slug}")

        # Get petition details
        data = self.get_petition_data(url)
        print(f"[*] Title: {data['title']}")
        print(f"[*] Signatures: {data['signatures']:,}")

        # Get ALL comments via infinite scroll
        comments = self.get_all_comments(url)
        data['comments'] = comments
        data['total_comments'] = len(comments)
        data['scraped_at'] = datetime.now().isoformat()

        print(f"[*] Total comments extracted: {len(comments)}")

        return data


def display(data):
    """Display formatted output."""
    w = 70
    lines = []

    lines.append("\n" + "=" * w)
    lines.append("PETITION DETAILS")
    lines.append("=" * w)
    lines.append(f"\nURL:        {data['url']}")
    lines.append(f"Title:      {data['title']}")
    lines.append(f"Author:     {data['author']}")
    if data.get('target'):
        lines.append(f"Target:     {data['target']}")
    lines.append(f"Signatures: {data['signatures']:,}")
    if data.get('date_created'):
        lines.append(f"Created:    {data['date_created']}")

    lines.append(f"\n{'-' * w}")
    lines.append("DESCRIPTION")
    lines.append("-" * w)

    # Word wrap
    desc = data.get('description', 'No description')
    words = desc.split()
    line = ""
    for word in words:
        if len(line) + len(word) + 1 <= w:
            line += (" " if line else "") + word
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)

    lines.append(f"\n{'=' * w}")
    lines.append(f"COMMENTS ({data['total_comments']} total)")
    lines.append("=" * w)

    if data['comments']:
        for i, c in enumerate(data['comments'], 1):
            lines.append(f"\n[{i}] {c['name']} - {c['date']}")

            # Wrap comment text
            words = c['comment'].split()
            line = '    "'
            for word in words:
                if len(line) + len(word) + 1 <= w:
                    line += (" " if len(line) > 5 else "") + word
                else:
                    lines.append(line)
                    line = "     " + word
            if line.strip():
                lines.append(line + '"')
    else:
        lines.append("\n    No comments found.")

    return '\n'.join(lines)


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python change_scraper.py <petition_url>")
        print("\nExample:")
        print('  python change_scraper.py "https://www.change.org/p/petition-name"')
        sys.exit(1)

    url = sys.argv[1]

    try:
        scraper = ChangeOrgScraper()
        data = scraper.scrape(url)

        # Save JSON first
        with open('petition_data.json', 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        # Display output
        try:
            print(display(data))
        except UnicodeEncodeError:
            # Windows console unicode fallback
            print(display(data).encode('ascii', 'replace').decode('ascii'))

        print(f"\n{'=' * 70}")
        print(f"[+] Data saved to: petition_data.json")
        print(f"[+] Total comments: {data['total_comments']}")
        print("=" * 70)

    except Exception as e:
        print(f"\n[!] Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
