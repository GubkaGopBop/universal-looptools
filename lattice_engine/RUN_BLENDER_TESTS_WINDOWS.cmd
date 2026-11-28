@echo off
setlocal
cd /d "%~dp0"
set "BLENDER_EXE=%~1"
if not defined BLENDER_EXE (
    echo Enter full path to blender.exe, without quotes.
    set /p "BLENDER_EXE=Blender executable: "
)
set "BLENDER_EXE=%BLENDER_EXE:"=%"
if not exist "%BLENDER_EXE%" (
    echo Blender executable not found.
    pause
    exit /b 1
)
set "BLENDER_USER_RESOURCES=%TEMP%\LLT-test-%RANDOM%-%RANDOM%"
set "LOG=%~dp0blender-test-report.txt"
"%BLENDER_EXE%" --version > "%LOG%" 2>&1
"%BLENDER_EXE%" --background --factory-startup --python-exit-code 1 --python test_blender.py >> "%LOG%" 2>&1
set "RESULT=%ERRORLEVEL%"
"%BLENDER_EXE%" --background --factory-startup --python-exit-code 1 --python test_blender_undo.py >> "%LOG%" 2>&1
if errorlevel 1 set "RESULT=1"
"%BLENDER_EXE%" --background --factory-startup --python-exit-code 1 --python test_blender_ui.py >> "%LOG%" 2>&1
if errorlevel 1 set "RESULT=1"
"%BLENDER_EXE%" --background --factory-startup --python-exit-code 1 --python-expr "import sys,unittest; sys.path.insert(0,'.'); s=unittest.defaultTestLoader.loadTestsFromNames(['test_geometry','test_transform','test_regressions','test_compatibility','test_advanced','test_ui']); r=unittest.TextTestRunner(verbosity=2).run(s); assert r.wasSuccessful()" >> "%LOG%" 2>&1
if errorlevel 1 set "RESULT=1"
echo Result code: %RESULT% >> "%LOG%"
echo Report: "%LOG%"
if "%RESULT%"=="0" (echo All launched tests passed.) else (echo One or more tests failed. Please share the report.)
pause
exit /b %RESULT%
