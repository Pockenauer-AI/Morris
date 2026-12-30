@echo off
setlocal
cd /d "%~dp0.."
if not defined ZSTD_ROOT set "ZSTD_ROOT=%USERPROFILE%\miniconda3\Library"
set "FINDER=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
for /f "usebackq tokens=*" %%I in (`"%FINDER%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VSROOT=%%I"
if not defined VSROOT exit /b 1
call "%VSROOT%\VC\Auxiliary\Build\vcvars64.bat" || exit /b 1
set "TOOLS=%VSROOT%\Common7\IDE\CommonExtensions\Microsoft\CMake"
set "PATH=%TOOLS%\CMake\bin;%TOOLS%\Ninja;%PATH%"
cmake -S tablebase -B build\teacher -G Ninja -DCMAKE_BUILD_TYPE=Release "-DZSTD_ROOT=%ZSTD_ROOT%" || exit /b 1
cmake --build build\teacher --parallel 1 || exit /b 1
