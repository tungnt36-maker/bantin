@echo off
cd /d "%~dp0"
where pyw >/dev/null 2>&1 && (start "" pyw tom_tat_tin.py) || (start "" pythonw tom_tat_tin.py)
