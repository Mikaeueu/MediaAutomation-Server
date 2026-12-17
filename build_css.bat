@echo off
rem Gera app\static\css\app.css a partir dos templates (precisa do Node.js).
cd /d "%~dp0"
call npx --yes tailwindcss@3.4.19 -c tailwind.config.js -i app\static\css\tailwind.src.css -o app\static\css\app.css --minify
