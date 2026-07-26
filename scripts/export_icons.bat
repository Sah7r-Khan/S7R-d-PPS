@echo off
REM Requires inkscape in PATH
if exist "%ProgramFiles%\Inkscape\bin\inkscape.exe" (
  set INK="%ProgramFiles%\Inkscape\bin\inkscape.exe"
) else (
  set INK=inkscape
)
%INK% assets\logo\logo-monogram.svg --export-type=png --export-filename=assets\icons\icon-256.png --export-width=256 --export-height=256
%INK% assets\logo\logo-monogram.svg --export-type=png --export-filename=assets\icons\icon-128.png --export-width=128 --export-height=128
%INK% assets\logo\logo-monogram.svg --export-type=png --export-filename=assets\icons\icon-64.png --export-width=64 --export-height=64
echo Icons exported.
