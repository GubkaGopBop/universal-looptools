@echo off
setlocal
cd /d "%~dp0"
set "BLENDER_EXE=%~1"
if not defined BLENDER_EXE set /p "BLENDER_EXE=Full path to blender.exe: "
set "BLENDER_EXE=%BLENDER_EXE:"=%"
if not exist "%BLENDER_EXE%" (
  echo Blender executable not found.
  pause
  exit /b 1
)
set "BLENDER_USER_RESOURCES=%TEMP%\ULT-test-%RANDOM%-%RANDOM%"
set "LOG=%~dp0blender-test-report.txt"
set RESULT=0
"%BLENDER_EXE%" --version > "%LOG%" 2>&1
"%BLENDER_EXE%" --background --factory-startup --python-exit-code 1 --python test_blender_universal.py >> "%LOG%" 2>&1
if errorlevel 1 set RESULT=1
for %%T in (test_blender.py test_blender_undo.py test_blender_ui.py) do (
  "%BLENDER_EXE%" --background --factory-startup --python-exit-code 1 --python "lattice_engine\%%T" >> "%LOG%" 2>&1
  if errorlevel 1 set RESULT=1
)
"%BLENDER_EXE%" --background --factory-startup --python-exit-code 1 --python-expr "import sys,unittest; sys.path[:0]=['lattice_engine','.']; s=unittest.defaultTestLoader.loadTestsFromNames(['test_geometry','test_transform','test_regressions','test_compatibility','test_advanced','test_ui']); assert unittest.TextTestRunner(verbosity=2).run(s).wasSuccessful()" >> "%LOG%" 2>&1
if errorlevel 1 set RESULT=1
echo Result code: %RESULT% >> "%LOG%"
echo Report: "%LOG%"
pause
exit /b %RESULT%
