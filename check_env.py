#!/usr/bin/env python3
"""
Environment check for the Change.org Scraper
==============================================

Automatically installs dependencies and verifies browser availability.
Works on Windows, macOS, and Linux.

Usage:
    python check_env.py
"""

import subprocess
import sys
import platform
import shutil


def print_header(text):
    print(f"\n{'='*60}")
    print(f"  {text}")
    print('='*60)


def print_status(item, status, note=""):
    symbol = "OK" if status else "X "
    print(f"  [{symbol}] {item} {note}")


def run_command(cmd, capture=True):
    """Run a shell command and return success status."""
    try:
        if capture:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            return result.returncode == 0, result.stdout
        else:
            result = subprocess.run(cmd, shell=True)
            return result.returncode == 0, ""
    except Exception as e:
        return False, str(e)


def check_python():
    """Check Python version."""
    version = sys.version_info
    ok = version.major >= 3 and version.minor >= 7
    version_str = f"{version.major}.{version.minor}.{version.micro}"
    return ok, version_str


def check_pip():
    """Check if pip is available."""
    return shutil.which("pip") is not None or shutil.which("pip3") is not None


def install_requirements():
    """Install Python dependencies."""
    print("\nInstalling Python dependencies...")

    # Try pip, then pip3
    pip_cmd = "pip" if shutil.which("pip") else "pip3"

    success, output = run_command(f"{pip_cmd} install -r requirements.txt", capture=False)
    return success


def check_browser():
    """Check for available browsers."""
    system = platform.system()
    browsers = []

    if system == "Windows":
        # Check Edge
        edge_paths = [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        ]
        for path in edge_paths:
            import os
            if os.path.exists(path):
                browsers.append(("Edge", path))
                break

        # Check Chrome
        chrome_paths = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        ]
        for path in chrome_paths:
            import os
            if os.path.exists(path):
                browsers.append(("Chrome", path))
                break

    elif system == "Darwin":  # macOS
        if shutil.which("msedge") or shutil.which("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"):
            browsers.append(("Edge", "msedge"))
        if shutil.which("google-chrome") or shutil.which("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
            browsers.append(("Chrome", "chrome"))

    else:  # Linux
        if shutil.which("microsoft-edge") or shutil.which("msedge"):
            browsers.append(("Edge", "microsoft-edge"))
        if shutil.which("google-chrome") or shutil.which("chromium-browser") or shutil.which("chromium"):
            browsers.append(("Chrome", "chrome"))

    return browsers


def check_selenium():
    """Check if Selenium is properly installed."""
    try:
        import selenium
        return True, selenium.__version__
    except ImportError:
        return False, None


def check_webdriver_manager():
    """Check if webdriver-manager is installed."""
    try:
        import webdriver_manager
        return True, webdriver_manager.__version__
    except ImportError:
        return False, None


def test_scraper():
    """Quick test to verify the scraper can import."""
    try:
        # Just check imports work
        import requests
        from bs4 import BeautifulSoup
        from selenium import webdriver
        from webdriver_manager.microsoft import EdgeChromiumDriverManager
        return True
    except ImportError as e:
        return False


def main():
    print_header("Change.org Scraper Environment Check")

    system = platform.system()
    print(f"\n  System: {system} ({platform.platform()})")

    # Check Python
    print_header("Checking Python")
    py_ok, py_version = check_python()
    print_status(f"Python {py_version}", py_ok, "(need 3.7+)" if not py_ok else "")

    if not py_ok:
        print("\n  ERROR: Python 3.7 or higher is required.")
        print("  Please install from https://python.org")
        sys.exit(1)

    # Check pip
    pip_ok = check_pip()
    print_status("pip available", pip_ok)

    if not pip_ok:
        print("\n  ERROR: pip is not available.")
        print("  Please install pip or run: python -m ensurepip")
        sys.exit(1)

    # Install requirements
    print_header("Installing Dependencies")
    req_ok = install_requirements()

    if not req_ok:
        print("\n  WARNING: Some dependencies may have failed to install.")
        print("  Try running manually: pip install -r requirements.txt")

    # Verify installations
    print_header("Verifying Installation")

    try:
        import requests
        print_status("requests", True, f"v{requests.__version__}")
    except:
        print_status("requests", False)

    try:
        import bs4
        print_status("beautifulsoup4", True, f"v{bs4.__version__}")
    except:
        print_status("beautifulsoup4", False)

    sel_ok, sel_ver = check_selenium()
    print_status("selenium", sel_ok, f"v{sel_ver}" if sel_ver else "")

    wdm_ok, wdm_ver = check_webdriver_manager()
    print_status("webdriver-manager", wdm_ok, f"v{wdm_ver}" if wdm_ver else "")

    # Check browsers
    print_header("Checking Browsers")
    browsers = check_browser()

    if browsers:
        for name, path in browsers:
            print_status(f"{name} browser", True, f"found")
    else:
        print_status("No supported browser found", False)
        print("\n  WARNING: No supported browser detected.")
        print("  Please install Microsoft Edge or Google Chrome.")
        if system == "Linux":
            print("\n  Linux install commands:")
            print("    Edge:   https://www.microsoft.com/edge")
            print("    Chrome: sudo apt install google-chrome-stable")

    # Final status
    print_header("Check Complete")

    all_ok = py_ok and pip_ok and sel_ok and wdm_ok and len(browsers) > 0

    if all_ok:
        print("\n  Everything is ready!")
        print("\n  Usage:")
        print('    python change_scraper.py "https://www.change.org/p/petition-name"')
    else:
        print("\n  Check completed with warnings. Check messages above.")
        print("  The scraper may still work if at least one browser is available.")

    print("")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
