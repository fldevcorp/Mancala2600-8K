@echo off
REM Assemble src\mancala.asm into bin\mancala.bin.  "build.bat run" also opens it in Stella.
setlocal
REM dasm and vcs.h come with batari Basic; wasmtime runs dasm.
REM Forward slashes: under wasmtime, backslashes do not separate folders.
set bB=C:/batari/bB
cd /d "%~dp0"
if not exist bin mkdir bin
if exist bin\mancala.bin del bin\mancala.bin
python tools\gentables.py
wasmtime run --dir . --dir "%bB%" "%bB%/dasm.wasm" src/mancala.asm -Isrc -I"%bB%/includes" -f3 -obin/mancala.bin -sbin/mancala.sym -lbin/mancala.lst
set FAILED=%ERRORLEVEL%
set SIZE=0
if exist bin\mancala.bin for %%F in (bin\mancala.bin) do set SIZE=%%~zF
if not "%FAILED%"=="0" set SIZE=0
if not "%SIZE%"=="8192" (
  if exist bin\mancala.bin del bin\mancala.bin
  echo ### BUILD FAILED: no complete 8K .bin produced
  exit /b 1
)
if /i "%1"=="run" start "" "C:\Program Files\Stella\Stella.exe" "%~dp0bin\mancala.bin"
endlocal
