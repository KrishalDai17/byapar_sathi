@echo off
title Pasal Sathi (पसल साथी)
echo ====================================================
echo        PASAL SATHI (पसल साथी) - Store Server
echo ====================================================
echo.
echo [1] Laptop / Computer मा चलाउन:
echo     Browser खोल्नुहोस् र यो लिंक खोल्नुहोस्:
echo     http://localhost:8001
echo.
echo [2] Mobile / Tablet मा App जसरी चलाउन:
echo     पसलको Wi-Fi मा मोबाइल जोड्नुहोस् र यो ल्यापटपको IP हाल्नुहोस्।
echo     (उदाहरण: http://192.168.101.12:8001)
echo.
echo [3] १००%% अफलाइन चल्छ (इन्टरनेट नहुँदा पनि बिलिङ रोकिँदैन)।
echo ====================================================
echo.
.\.venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8001
pause
