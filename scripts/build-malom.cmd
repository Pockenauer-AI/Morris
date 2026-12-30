@echo off
setlocal
cd /d "%~dp0.."
if not defined MORRIS_PYTHON set "MORRIS_PYTHON=%USERPROFILE%\miniconda3\python.exe"
set "FINDER=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
for /f "usebackq tokens=*" %%I in (`"%FINDER%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VSROOT=%%I"
if not defined VSROOT exit /b 1
call "%VSROOT%\VC\Auxiliary\Build\vcvars64.bat" || exit /b 1
if "%1"=="reader" goto reader
"%MORRIS_PYTHON%" -B scripts\malom_reference.py || exit /b 1
pushd build\m2b\reference
"%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\vbc.exe" /nologo /optimize+ /imports:System,System.Collections.Generic /out:..\moves.exe generator.vb || exit /b 1
cl /nologo /EHsc /std:c++17 /O2 /DNDEBUG /DWRAPPER /I. /W1 ..\..\..\tests\malom_ref.cpp hash.cpp sector.cpp eval_elem.cpp symmetries.cpp symmetries_slow.cpp sec_val.cpp /Fe:..\reference.exe || exit /b 1
popd
if "%1"=="reference" exit /b 0
:reader
pushd build\m2b
cl /nologo /EHsc /std:c++20 /O2 /DNDEBUG /I..\.. /W4 /LD ..\..\tablebase\malom.cpp bcrypt.lib /Fe:malom.dll || exit /b 1
if not defined ZSTD_ROOT set "ZSTD_ROOT=%USERPROFILE%\miniconda3\Library"
cl /nologo /EHsc /std:c++20 /O2 /DNDEBUG /constexpr:steps10000000 /I..\.. /I"%ZSTD_ROOT%\include" /W4 ..\..\tests\malom_audit.cpp malom.obj bcrypt.lib psapi.lib "%ZSTD_ROOT%\lib\zstd.lib" /Fe:audit.exe || exit /b 1
copy /y "%ZSTD_ROOT%\bin\zstd.dll" . >nul
cl /nologo /EHsc /std:c++20 /O2 /DNDEBUG /constexpr:steps10000000 /I..\.. /W4 /Fobench.obj ..\..\benchmarks\malom.cpp malom.obj bcrypt.lib psapi.lib /Fe:bench.exe || exit /b 1
cl /nologo /EHsc /std:c++20 /O2 /DNDEBUG /I..\.. /W4 ..\..\tests\malom_scan.cpp malom.obj bcrypt.lib /Fe:scan.exe || exit /b 1
popd
