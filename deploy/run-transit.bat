@echo off
REM LA28 transit routing service (uvicorn + r5py/R5) for Windows.
REM Run manually to test, or install as a service with NSSM (see DEPLOY.md).
REM Needs JDK 21 — set JAVA_HOME to your JDK 21 install.

set "JAVA_HOME=C:\Program Files\Java\jdk-21"
set "PATH=%JAVA_HOME%\bin;%PATH%"

cd /d D:\projects\la28-venues
.venv\Scripts\uvicorn.exe service.transit_router:app --host 127.0.0.1 --port 8201
