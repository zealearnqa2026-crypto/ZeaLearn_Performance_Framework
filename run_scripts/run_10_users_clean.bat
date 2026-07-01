@echo off
echo Cleaning old Allure and report files...
rmdir /s /q allure-results 2>nul
rmdir /s /q allure-report 2>nul
mkdir allure-results

echo Starting 10-user ZeaLearn performance test...
python -m pytest tests/test_10_parallel_users_next_driven_performance.py -n 10 -v -s --alluredir=allure-results

echo Generating Allure report...
allure generate allure-results -o allure-report --clean

echo Opening Allure report...
allure open allure-report
