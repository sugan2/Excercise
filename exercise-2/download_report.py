import logging
import os
import time
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def build_driver(download_dir: Path, headless: bool = False) -> webdriver.Chrome:
    download_dir.mkdir(parents=True, exist_ok=True)
    options = Options()
    if headless:
        options.add_argument("--headless=new")

    prefs = {
        "download.default_directory": str(download_dir.resolve()),
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True,
    }
    options.add_experimental_option("prefs", prefs)
    return webdriver.Chrome(options=options)


def wait_for_download_complete(download_dir: Path, timeout: int = 30) -> Path:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        in_progress = list(download_dir.glob("*.crdownload")) + list(
            download_dir.glob("*.tmp")
        )
        completed = [
            f
            for f in download_dir.iterdir()
            if f.is_file()
            and not f.name.startswith(".")
            and f.suffix not in {".crdownload", ".tmp"}
            and f.stat().st_size > 0
        ]
        if completed and not in_progress:
            return max(completed, key=lambda p: p.stat().st_mtime)
        time.sleep(0.5)
    raise TimeoutException("Timed out waiting for download to finish.")


def run_once(url: str, download_dir: Path) -> Path:
    driver = build_driver(download_dir=download_dir, headless=False)
    wait = WebDriverWait(driver, 20)
    try:
        driver.get(url)
        file_link = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, "//div[@class='example']//a[contains(text(), '.txt')]")
            )
        )
        file_link.click()
        return wait_for_download_complete(download_dir=download_dir, timeout=30)
    finally:
        driver.quit()


def download_with_retry(url: str, download_dir: Path, max_attempts: int = 3) -> Path:
    for attempt in range(1, max_attempts + 1):
        for old_file in download_dir.glob("*"):
            if old_file.is_file():
                old_file.unlink()
        try:
            logger.info("Attempt %d/%d", attempt, max_attempts)
            saved_file = run_once(url=url, download_dir=download_dir)
            logger.info("Downloaded file: %s", saved_file)
            return saved_file
        except (TimeoutException, WebDriverException) as exc:
            logger.warning("Attempt %d/%d failed: %s", attempt, max_attempts, exc)
            if attempt < max_attempts:
                time.sleep(2 ** (attempt - 1))
    raise RuntimeError("All retry attempts failed.")


if __name__ == "__main__":
    username = os.environ.get("PORTAL_USERNAME")
    password = os.environ.get("PORTAL_PASSWORD")
    url = os.environ.get(
        "PORTAL_LOGIN_URL", "https://the-internet.herokuapp.com/download"
    )
    download_with_retry(url=url, download_dir=Path("./tmp_reports"))