@echo off
cd /d "%~dp0"
if not exist ".runtime\qwen.gguf" goto setup
if not exist ".runtime\vision.gguf" goto setup
if not exist ".runtime\llama\llama-server.exe" goto setup
start "" pythonw.exe "%~dp0agent.py" %*
exit /b
:setup
call Setup.cmd
