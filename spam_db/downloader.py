import time
import zipfile
from io import BytesIO
from pathlib import Path

import requests
from loguru import logger

MAX_RETRIES = 3


def download_and_extract_zip(url: str, extract_to: Path) -> None:
    logger.info("Downloading database snapshot")
    for attempt in range(MAX_RETRIES + 1):
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            break
        except requests.RequestException as exc:
            error = type(exc).__name__
            if attempt == MAX_RETRIES:
                raise RuntimeError(f"Database download failed ({error})") from None
            logger.warning(
                "Download failed ({}), retry {}/{}",
                error,
                attempt + 1,
                MAX_RETRIES,
            )
            time.sleep(5)

    with zipfile.ZipFile(BytesIO(response.content)) as archive:
        names = archive.namelist()
        if len(set(names)) != len(names):
            msg = "Duplicate archive member"
            raise ValueError(msg)
        archive.extractall(extract_to)
    logger.info("Extracted {:,} archive entries", len(names))
