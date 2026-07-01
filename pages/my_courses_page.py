import os
import time
import allure
from utils.retry_helpers import safe_network_idle, attach_page_snapshot


class MyCoursesPage:
    def __init__(self, page, config):
        self.page = page
        self.config = config

    async def open_course_by_search_enter(self, base_url, course_name, perf=None):
        start = time.time()

        worker = os.environ.get("PYTEST_XDIST_WORKER", "gw0")
        worker_index = int(worker.replace("gw", "")) if worker.startswith("gw") else 0
        await self.page.wait_for_timeout(worker_index * self.config.get("stagger_course_search_ms", 5000))

        max_attempts = self.config.get("course_open_attempts", 4)

        for attempt in range(1, max_attempts + 1):
            try:
                await self.page.goto(
                    f"{base_url}/courses",
                    wait_until="domcontentloaded",
                    timeout=self.config.get("default_timeout_ms", 180000)
                )
                await self.page.wait_for_load_state("domcontentloaded")
                await safe_network_idle(self.page, 45000)
                await self.page.wait_for_timeout(self.config.get("page_load_wait_ms", 15000))

                await self.page.get_by_text("Your Courses", exact=False).wait_for(
                    state="visible",
                    timeout=self.config.get("default_timeout_ms", 180000)
                )

                await self.page.wait_for_timeout(self.config.get("login_stabilization_wait_ms", 25000))

                search = self.page.locator("input[placeholder='Search courses and pages...']").first
                await search.wait_for(state="visible", timeout=self.config.get("default_timeout_ms", 180000))
                await search.scroll_into_view_if_needed()
                await search.click(force=True)
                await self.page.wait_for_timeout(1500)
                await search.fill("")
                await self.page.wait_for_timeout(1000)
                await search.fill(course_name)

                await self.page.wait_for_timeout(self.config.get("course_search_wait_ms", 15000))
                await search.press("Enter")

                await self.page.wait_for_load_state("domcontentloaded")
                await safe_network_idle(self.page, 45000)
                await self.page.wait_for_timeout(self.config.get("course_open_wait_ms", 25000))

                if self.page.url.rstrip("/").endswith("/courses"):
                    course_result = self.page.get_by_text(course_name, exact=False).first

                    if await course_result.count() > 0:
                        await course_result.wait_for(
                            state="visible",
                            timeout=self.config.get("default_timeout_ms", 180000)
                        )
                        await course_result.scroll_into_view_if_needed()
                        await self.page.wait_for_timeout(2000)
                        await course_result.click(force=True)

                        await self.page.wait_for_load_state("domcontentloaded")
                        await safe_network_idle(self.page, 45000)
                        await self.page.wait_for_timeout(self.config.get("course_open_wait_ms", 25000))

                if not self.page.url.rstrip("/").endswith("/courses"):
                    await self.page.wait_for_timeout(8000)
                    if perf:
                        perf.mark(f"COURSE_SEARCH::{course_name}", start, extra={"attempt": attempt, "worker": worker})
                    return

                await attach_page_snapshot(self.page, f"Course open attempt {attempt} page text")
                raise AssertionError(f"Course did not open from top global search: {course_name}")

            except Exception as exc:
                allure.attach(str(exc), f"Course search/open attempt {attempt} failed: {course_name}", allure.attachment_type.TEXT)

                if attempt == max_attempts:
                    if perf:
                        perf.mark(f"COURSE_SEARCH::{course_name}", start, status="FAIL", extra={"attempt": attempt, "error": str(exc)})
                    await self.page.screenshot(
                        path=f"reports/course_open_failed_{course_name.replace(' ', '_').replace('&', 'and')}.png",
                        full_page=True
                    )
                    raise

                try:
                    await self.page.reload(wait_until="domcontentloaded", timeout=90000)
                except Exception:
                    pass

                await self.page.wait_for_timeout(20000)
