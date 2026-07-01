import os
import time
import allure
from utils.retry_helpers import safe_network_idle


class LoginPage:
    def __init__(self, page):
        self.page = page

    async def login(self, base_url, username, password, perf=None, config=None):
        start = time.time()
        config = config or {}

        worker = os.environ.get("PYTEST_XDIST_WORKER", "gw0")
        worker_index = int(worker.replace("gw", "")) if worker.startswith("gw") else 0
        await self.page.wait_for_timeout(worker_index * config.get("stagger_login_ms", 7000))

        max_attempts = config.get("login_attempts", 4)

        for attempt in range(1, max_attempts + 1):
            try:
                await self.page.goto(f"{base_url}/login", wait_until="domcontentloaded", timeout=config.get("default_timeout_ms", 180000))
                await self.page.wait_for_load_state("domcontentloaded")
                await safe_network_idle(self.page, 30000)
                await self.page.wait_for_timeout(18000)

                email = self.page.get_by_placeholder("Email").first
                password_box = self.page.get_by_placeholder("Password").first
                sign_in = self.page.get_by_role("button", name="Sign in").first

                await email.wait_for(state="visible", timeout=config.get("default_timeout_ms", 180000))
                await password_box.wait_for(state="visible", timeout=config.get("default_timeout_ms", 180000))
                await sign_in.wait_for(state="visible", timeout=config.get("default_timeout_ms", 180000))

                await email.click(force=True)
                await self.page.wait_for_timeout(2000)
                await email.fill("")
                await self.page.wait_for_timeout(1000)
                await email.fill(username)

                await password_box.click(force=True)
                await self.page.wait_for_timeout(2000)
                await password_box.fill("")
                await self.page.wait_for_timeout(1000)
                await password_box.fill(password)

                await self.page.wait_for_timeout(5000)
                await sign_in.click(force=True)

                await self.page.wait_for_load_state("domcontentloaded")
                await safe_network_idle(self.page, 45000)
                await self.page.wait_for_timeout(25000)

                await self.page.get_by_text("My Courses", exact=True).wait_for(
                    state="visible",
                    timeout=config.get("default_timeout_ms", 180000)
                )

                await self.page.wait_for_timeout(10000)

                if perf:
                    perf.mark("LOGIN", start, extra={"attempt": attempt, "worker": worker})
                return

            except Exception as exc:
                allure.attach(str(exc), f"Login attempt {attempt} failed for {username}", allure.attachment_type.TEXT)

                if attempt == max_attempts:
                    if perf:
                        perf.mark("LOGIN", start, status="FAIL", extra={"attempt": attempt, "error": str(exc)})
                    safe_user = username.replace("@", "_").replace("+", "_").replace(".", "_")
                    await self.page.screenshot(path=f"reports/login_failed_{safe_user}.png", full_page=True)
                    raise

                try:
                    await self.page.reload(wait_until="domcontentloaded", timeout=90000)
                except Exception:
                    pass

                await self.page.wait_for_timeout(25000)
