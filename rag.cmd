@echo off
rem Run pipeline stages without installing the package:  rag.cmd ingest clean
rem Uses the project .venv if it exists, otherwise python from PATH.
set PYTHONPATH=%~dp0src;%PYTHONPATH%
set PYTHONIOENCODING=utf-8
if exist "%~dp0.venv\Scripts\python.exe" (
  "%~dp0.venv\Scripts\python.exe" -m rag %*
) else (
  python -m rag %*
)
