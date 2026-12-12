@echo off
cd /d "%PWD%"
"C:\Users\35282\AppData\Local\Programs\Python\Python312\python.exe" -u tools\fetch_wiki.py 40 > fetchbat.log 2>&1
echo EXITCODE=%ERRORLEVEL% >> fetchbat.log
