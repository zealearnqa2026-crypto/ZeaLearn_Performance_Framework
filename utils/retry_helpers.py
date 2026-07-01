import allure

async def safe_network_idle(page, timeout=30000):
    try:
        await page.wait_for_load_state("networkidle", timeout=timeout)
    except Exception as exc:
        allure.attach(str(exc), "networkidle skipped/warning", allure.attachment_type.TEXT)

async def attach_page_snapshot(page, name):
    try:
        text = await page.locator("body").inner_text(timeout=5000)
        allure.attach(text[:8000], name, allure.attachment_type.TEXT)
    except Exception:
        pass
