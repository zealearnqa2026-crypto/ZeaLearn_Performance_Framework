import pytest
import allure
from pages.login_page import LoginPage
from pages.my_courses_page import MyCoursesPage
from engines.next_driven_course_engine import NextDrivenCourseEngine
from utils.csv_reader import load_users_10, load_course_mapping_10
from utils.performance import PerfTracker, build_dashboard


@pytest.mark.asyncio
@pytest.mark.performance
@pytest.mark.parametrize("user", load_users_10())
async def test_10_parallel_users_next_driven_performance(page, config, user):
    username = user["username"]
    courses = load_course_mapping_10().get(username, [])
    assert courses, f"No courses mapped for {username}"

    perf = PerfTracker(username)

    with allure.step(f"Login: {username}"):
        await LoginPage(page).login(config["base_url"], username, user["password"], perf, config)

    for course in courses:
        with allure.step(f"Open course: {course}"):
            await MyCoursesPage(page, config).open_course_by_search_enter(config["base_url"], course, perf)

        with allure.step(f"Traverse course: {course}"):
            await NextDrivenCourseEngine(page, config, perf).traverse_course(course)

    perf.save()
    build_dashboard()
