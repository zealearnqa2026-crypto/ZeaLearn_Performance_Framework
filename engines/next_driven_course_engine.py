import re
import time
import allure
from playwright.async_api import expect


class NextDrivenCourseEngine:

    def __init__(self, page, config, perf=None):
        self.page = page
        self.config = config
        self.perf = perf

    async def traverse_course(self, course_name):
        start = time.time()
        await self.open_lesson_1_1()

        for index in range(1, self.config.get("max_pages_per_course", 40) + 1):
            with allure.step(f"{course_name} - Page {index}"):
                page_type = await self.detect_page_type()
                allure.attach(page_type, "Detected Page Type", allure.attachment_type.TEXT)

                if page_type == "VIDEO":
                    moved = await self.handle_video(f"{course_name} page {index}")
                elif page_type == "QUIZ":
                    moved = await self.handle_quiz(f"{course_name} page {index}")
                else:
                    moved = await self.handle_content(f"{course_name} page {index}")

                if not moved:
                    break

                await self.page.wait_for_timeout(self.config.get("post_action_wait_ms", 7000))

        if self.perf:
            self.perf.mark(f"COURSE_TOTAL::{course_name}", start)

    async def open_lesson_1_1(self):
        await self.page.evaluate("window.scrollTo(0, 0)")
        await self.page.wait_for_timeout(2000)

        clicked = await self.page.evaluate("""
        () => {
            const norm = s => (s || '').replace(/\\s+/g, ' ').trim();

            const lesson = [...document.querySelectorAll('span')]
                .find(el => norm(el.innerText) === '1.1 Welcome');

            if (!lesson) {
                const section = [...document.querySelectorAll('div,button,span')]
                    .find(el => norm(el.innerText).startsWith('1 - Introduction'));
                if (section) section.click();
            }

            const target = [...document.querySelectorAll('span')]
                .find(el => norm(el.innerText) === '1.1 Welcome');

            if (!target) return false;

            target.scrollIntoView({ block: 'center' });
            target.click();
            return true;
        }
        """)

        if not clicked:
            raise AssertionError("Unable to click exact 1.1 Welcome lesson.")

        await self.page.wait_for_timeout(5000)

        if await self.page.locator("text=Lesson Video").count() == 0:
            await self.page.screenshot(path="reports/not_on_1_1_video.png", full_page=True)
            raise AssertionError("1.1 Welcome opened, but Lesson Video was not found.")

    async def detect_page_type(self):
        if await self.page.locator("text=Lesson Video").count() > 0:
            return "VIDEO"
        if await self.page.get_by_role("button", name=re.compile("Submit Quiz|Submit", re.I)).count() > 0:
            return "QUIZ"
        return "CONTENT"

    async def click_mark_completed_if_enabled(self):
        completed = self.page.locator("span.jsx-450443eb16fb66af.font-medium.text-sm", has_text="✓ Completed")
        if await completed.count() > 0:
            return

        mark_btn = self.page.get_by_role("button", name=re.compile("Mark as Completed", re.I))
        if await mark_btn.count() > 0:
            try:
                if await mark_btn.first.is_enabled():
                    await mark_btn.first.scroll_into_view_if_needed()
                    await mark_btn.first.click(force=True)
                    await self.page.wait_for_timeout(3000)
            except Exception:
                pass

    async def wait_for_video_completion_smart(self):
        await self.page.wait_for_function(
            """
            () => {
                const text = document.body.innerText;
                const match = text.match(/(\\d+):(\\d+)\\s*\\/\\s*(\\d+):(\\d+)/);
                if (!match) return false;

                const current = parseInt(match[1]) * 60 + parseInt(match[2]);
                const total = parseInt(match[3]) * 60 + parseInt(match[4]);

                return total > 0 && current >= total - 1;
            }
            """,
            timeout=self.config.get("video_completion_timeout_sec", 1200) * 1000
        )

        return "TIMER_COMPLETED"

    async def handle_video(self, label):
        start = time.time()

        await self.page.locator("text=Lesson Video").first.wait_for(state="visible", timeout=60000)
        await self.page.wait_for_timeout(2000)

        # Reset video to beginning before playing
        await self.page.evaluate("""
        () => {
            const videos = Array.from(document.querySelectorAll('video'));
            for (const video of videos) {
                try {
                    video.pause();
                    video.currentTime = 0;
                } catch (e) {}
            }

            const sliders = Array.from(document.querySelectorAll('[role="slider"], input[type="range"]'));
            for (const slider of sliders) {
                try {
                    slider.value = 0;
                    slider.dispatchEvent(new Event('input', { bubbles: true }));
                    slider.dispatchEvent(new Event('change', { bubbles: true }));
                } catch (e) {}
            }
        }
        """)

        await self.page.wait_for_timeout(3000)

        play = self.page.get_by_role("button", name=re.compile("Play", re.I))
        if await play.count() > 0:
            await play.first.click()

        if self.perf:
            self.perf.mark(f"VIDEO_START::{label}", start)

        completion_reason = await self.wait_for_video_completion_smart()
        allure.attach(completion_reason, "Video completion reason", allure.attachment_type.TEXT)

        await self.page.wait_for_timeout(3000)
        await self.page.evaluate("window.scrollTo({top: document.body.scrollHeight, behavior:'smooth'});")
        await self.page.wait_for_timeout(2000)

        await self.click_mark_completed_if_enabled()
        await self.page.wait_for_timeout(3000)

        next_span = self.page.locator("span.jsx-450443eb16fb66af.text-center", has_text="Next").first
        await next_span.wait_for(state="visible", timeout=60000)
        await next_span.scroll_into_view_if_needed()
        await next_span.evaluate("""span => {
            const button = span.closest('button');
            if (button) button.click();
        }""")

        await self.page.wait_for_timeout(5000)

        if self.perf:
            self.perf.mark(f"VIDEO::{label}", start, extra={"completion_reason": completion_reason})

        return True

    async def handle_quiz(self, label):
        start = time.time()
        await self.select_quiz_answers()
        await self.submit_quiz()

        correct_answers = await self.capture_correct_answers()
        allure.attach("\\n".join(correct_answers) or "No correct answers captured", "Correct Answers", allure.attachment_type.TEXT)

        retake = self.page.get_by_role("button", name=re.compile("Retake Quiz", re.I))
        if await retake.count() > 0:
            await retake.first.click()
            await self.page.wait_for_timeout(2000)
            await self.select_correct_answers(correct_answers)
            await self.submit_quiz()

        moved = await self.click_continue_or_next()

        if self.perf:
            self.perf.mark(f"QUIZ::{label}", start)

        return moved

    async def select_quiz_answers(self):
        clicked = await self.page.evaluate("""
        () => {
            const questions = Array.from(document.querySelectorAll('div, p, h1, h2, h3'))
                .filter(el => /^\\d+\\.\\s+/.test((el.innerText || '').trim()));

            let clicked = 0;

            for (const question of questions) {
                let container = question.parentElement;
                for (let depth = 0; depth < 6 && container; depth++, container = container.parentElement) {
                    const options = Array.from(container.querySelectorAll('span.text-sm.text-ink'))
                        .filter(el => {
                            const text = (el.innerText || '').trim();
                            const r = el.getBoundingClientRect();
                            return text.length > 2 && r.width > 50 && r.height > 10;
                        });

                    if (options.length > 0) {
                        options[0].scrollIntoView({ block: 'center' });
                        options[0].click();
                        clicked++;
                        break;
                    }
                }
            }
            return clicked;
        }
        """)
        allure.attach(str(clicked), "Quiz Options Clicked", allure.attachment_type.TEXT)
        await self.page.wait_for_timeout(1500)

    async def submit_quiz(self):
        submit = self.page.get_by_role("button", name=re.compile("Submit Quiz|Submit", re.I))
        if not await submit.first.is_enabled():
            await self.select_quiz_answers()
            await self.page.wait_for_timeout(2000)

        await expect(submit.first).to_be_enabled(timeout=60000)
        await submit.first.click()
        await self.page.wait_for_timeout(3500)

    async def capture_correct_answers(self):
        answers = []
        candidates = self.page.locator(".bg-green-50, .bg-green-100, .text-green-600, .border-green-500, [class*='green']")
        for i in range(min(await candidates.count(), 100)):
            try:
                text = (await candidates.nth(i).inner_text(timeout=500)).strip()
                text = " ".join(text.split())
                if text and text not in answers and len(text) < 250:
                    answers.append(text)
            except Exception:
                pass
        return answers

    async def select_correct_answers(self, answers):
        clicked = 0
        for answer in answers:
            try:
                option = self.page.get_by_text(answer, exact=True).first
                if await option.count() > 0:
                    await option.scroll_into_view_if_needed()
                    await option.click(timeout=2000)
                    clicked += 1
            except Exception:
                pass
        if clicked == 0:
            await self.select_quiz_answers()

    async def handle_content(self, label):
        start = time.time()
        await self.page.evaluate("window.scrollTo({top: document.body.scrollHeight, behavior:'smooth'});")
        await self.page.wait_for_timeout(2000)
        await self.click_mark_completed_if_enabled()
        moved = await self.click_continue_or_next()

        if self.perf:
            self.perf.mark(f"CONTENT::{label}", start)

        return moved

    async def click_continue_or_next(self):
        for button_name in ["Continue", "Next"]:
            button = self.page.get_by_role("button", name=re.compile(f"^{button_name}$", re.I))
            if await button.count() > 0:
                try:
                    await expect(button.first).to_be_enabled(timeout=60000)
                    await button.first.click()
                    return True
                except Exception:
                    pass
        return False
