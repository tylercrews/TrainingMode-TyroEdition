@echo off
setlocal

REM set directory to location of this file. Needed when drag n dropping across directories.
cd /d "%~dp0"

if not exist release-config.bat goto missing
if not exist patch.xdelta goto missing
call .\release-config.bat

set ISO="%~1"

if %ISO%=="" (
    echo Please drag a v1.02 NTSC melee iso on top of 'DRAG VANILLA MELEE HERE.bat'
    goto end
) else (
    echo iso: %ISO%
)

.\xdelta3.exe -f -d -s %ISO% patch.xdelta "%OUTPUT_ISO%" || ( echo ERROR: The ISO is not a valid source Melee iso & goto end )
echo %OUTPUT_ISO% has been successfully created in this folder!
goto end

:missing
echo ERROR: Missing patch.xdelta or release-config.bat. Run this from the Install folder of a whole TM-Tyro download, with its files kept together.

:end

REM pause if not run from command line
echo %CMDCMDLINE% | findstr /C:"/c">nul && pause
