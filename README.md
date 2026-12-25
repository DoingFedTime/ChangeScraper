# Change.org Petition Scraper

A Python scraper that extracts petition details and comments from Change.org petitions, using infinite scroll to load the comments.

## Demo

[![Watch the demo](https://img.youtube.com/vi/0lwM64d2d94/hqdefault.jpg)](https://youtu.be/0lwM64d2d94)

*Click the image to watch the full tutorial*

## Features

- **Petition Details**: URL, title, author, target, signature count, description, date created
- **Comments**: Uses Selenium to scroll through the whole comment list; comments are parsed on a best-effort basis
- **Auto Browser Detection**: Tries Edge first, then Chrome or Chromium, on any system
- **Cross-Platform**: Works on Windows, macOS, and Linux
- **Clean Output**: Formatted console display + structured JSON file

---

## Installation

### Windows

```bash
git clone https://github.com/DoingFedTime/ChangeScraper.git
cd ChangeScraper
pip install -r requirements.txt
```
Edge is built-in. You're ready to go.

### Linux (Ubuntu/Debian)

```bash
git clone https://github.com/DoingFedTime/ChangeScraper.git
cd ChangeScraper

# Create virtual environment (required on modern Linux)
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install Chrome
# 64-bit x86 only; on other CPUs install Chromium from your distribution
wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
sudo dpkg -i google-chrome-stable_current_amd64.deb
sudo apt -f install
```

### macOS

```bash
git clone https://github.com/DoingFedTime/ChangeScraper.git
cd ChangeScraper
pip3 install -r requirements.txt
```
Install Chrome from https://google.com/chrome if not already installed.

---

## Usage

```bash
python change_scraper.py "https://www.change.org/p/petition-name"
```

**Linux users**: Remember to activate your venv first:
```bash
source venv/bin/activate
python3 change_scraper.py "https://www.change.org/p/petition-name"
```

That's it. The scraper will:
1. Fetch petition details
2. Open a headless browser
3. Scroll through all comments (infinite scroll)
4. Save everything to `petition_data.json` in the current folder (each run overwrites it)

---

## Example

```bash
python change_scraper.py "https://www.change.org/p/example-petition"
```

Output:
```
============================================================
Change.org Petition Scraper
============================================================
[*] Petition: example-petition
[*] Fetching petition page...
[*] Title: Example Petition
[*] Signatures: 1,234
[*] Fetching ALL comments (infinite scroll)...
    Using Chrome browser
    Scrolling to load all comments... 1 2 3 4 5 done (8 scrolls)
[*] Total comments extracted: 120

======================================================================
PETITION DETAILS
======================================================================

URL:        https://www.change.org/p/example-petition
Title:      Example Petition
Author:     Jane Doe
Target:     Decision Maker: City Council
Signatures: 1,234
Created:    2025-01-01T00:00:00Z
...
```

---

## Output Format

### Console
Formatted, readable output with word-wrapped text.

### JSON File (`petition_data.json`)
```json
{
  "url": "https://www.change.org/p/petition-name",
  "title": "Petition Title",
  "signatures": 1234,
  "description": "Full petition description...",
  "author": "Author Name",
  "author_url": "https://www.change.org/u/123456",
  "target": "Decision Maker Name",
  "date_created": "2025-01-01T00:00:00Z",
  "comments": [
    {
      "name": "Commenter Name",
      "comment": "Their comment text...",
      "date": "3 days ago"
    }
  ],
  "total_comments": 56,
  "scraped_at": "2025-11-25T19:00:00.000000"
}
```

---

## How It Works

### Petition Details
- Fetches the petition page via HTTP request
- Parses HTML using BeautifulSoup
- Extracts structured data from `data-testid` attributes and LD+JSON schema

### Comments (Infinite Scroll)
1. Opens headless Chrome/Edge browser via Selenium
2. Navigates to the petition's comments page (`/p/slug/c`)
3. Scrolls to bottom, waits for content to load
4. Repeats until no new content appears (3 consecutive unchanged scrolls)
5. Parses all loaded comments from the final HTML

---

## Requirements

- Python 3.7+
- Google Chrome, Microsoft Edge, or Chromium browser
- Python packages (installed via requirements.txt):
  - `requests`
  - `beautifulsoup4`
  - `selenium`
  - `webdriver-manager`
- The first run downloads a matching browser driver through `webdriver-manager`, so it needs internet access to the browser vendors' download servers.

---

## Troubleshooting

### Linux: "externally-managed-environment" error
Use a virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Linux: no Chromium or Chrome package from apt
Install Chrome directly:
```bash
# 64-bit x86 only; on other CPUs install Chromium from your distribution
wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
sudo dpkg -i google-chrome-stable_current_amd64.deb
sudo apt -f install
```

### Check the setup

Run `python check_env.py` from the ChangeScraper folder. It installs the packages from `requirements.txt` with pip into the active environment (activate your venv first on Linux) and then reports which browser it found.

### "No browser available"
- **Windows**: Edge is built in and is tried first
- **Linux**: Install Chrome using the command above
- **macOS**: Install Chrome from https://google.com/chrome

### "Selenium not installed"
```bash
pip install selenium webdriver-manager
```

### "invalid literal for int()" while reading signatures
The signature count is read from the page text. If the page contains a comma directly before the word "supporters" (for example "Join, supporters"), the pattern matches the comma alone and the scraper stops with this `ValueError`. This is a known bug and is not fixed yet.

### Comments not loading
- Check your internet connection
- The petition may not have any comments yet
- Try running again (sometimes the page needs more time to load)

---

## License

GPL-3.0. See [LICENSE](LICENSE). Use responsibly and respect Change.org's terms of service.

## Disclaimer

This tool is for educational and research purposes. Always respect website terms of service and use responsibly. The authors are not responsible for misuse of this tool. The JSON output contains the names and comments of other people: keep it private and do not republish it.
