@echo off
cd /d "%~dp0"

echo === Snapshots shuru ===
python gsc_tracker.py snapshot sc-domain:seolyzerpro.com 28
python gsc_tracker.py snapshot sc-domain:seoboxpro.com 28
python gsc_tracker.py snapshot sc-domain:goldenworms.com 28

echo.
echo === Compare: seoboxpro.com ===
python gsc_tracker.py compare sc-domain:seoboxpro.com

echo.
echo === Compare: goldenworms.com ===
python gsc_tracker.py compare sc-domain:goldenworms.com

echo.
echo Kaam mukammal.
pause
