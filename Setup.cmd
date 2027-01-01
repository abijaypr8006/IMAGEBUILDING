@echo off
cd /d "%~dp0"
python -c "import sys; assert sys.version_info >= (3,11)" || goto fail
python setup_model.py || goto fail
call Start.cmd
exit /b
:fail
echo Setup failed. Check Python 3.11+ and Internet access, then retry Setup.cmd.
pause
exit /b 1
