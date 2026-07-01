import pytest
import allure
from pathlib import Path
from playwright.async_api import async_playwright
from utils.config_reader import load_config

ROOT = Path(__file__).resolve().parent

@pytest.fixture(scope="session")
def config():
    return load_config()

@pytest.fixture
async def page(config, request):
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=config.get("headless", False),
            slow_mo=config.get("slow_mo", 0),
            args=[
                "--start-maximized",
                "--disable-infobars",
                "--disable-notifications",
                "--disable-popup-blocking",
                "--ignore-certificate-errors",
                "--disable-dev-shm-usage",
                "--no-sandbox"
            ]
        )

        context = await browser.new_context(
            no_viewport=True,
            ignore_https_errors=True,
            record_video_dir=str(ROOT / "videos")
        )

        await context.tracing.start(screenshots=True, snapshots=True, sources=True)

        page = await context.new_page()
        page.set_default_timeout(config.get("default_timeout_ms", 180000))
        page.on("pageerror", lambda e: allure.attach(str(e), "Page Error", allure.attachment_type.TEXT))

        failed = False

        try:
            yield page
        except Exception:
            failed = True
            raise
        finally:
            test_name = request.node.name.replace("/", "_").replace("\\", "_").replace(":", "_")
            if failed:
                try:
                    await page.screenshot(path=str(ROOT / "screenshots" / f"{test_name}.png"), full_page=True)
                except Exception:
                    pass
                try:
                    await context.tracing.stop(path=str(ROOT / "traces" / f"{test_name}.zip"))
                except Exception:
                    pass
            else:
                try:
                    await context.tracing.stop()
                except Exception:
                    pass

            await context.close()
            await browser.close()
