@echo off
rem Запуск стадій конвеєра без встановлення пакета:  rag.cmd ingest clean
set PYTHONPATH=%~dp0src;%PYTHONPATH%
python -m rag %*
