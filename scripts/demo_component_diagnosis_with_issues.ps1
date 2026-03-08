# Demo Component Diagnosis with JASC codes - Simulated scenarios

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Component Diagnosis Demo with JASC Codes" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`nScenario 1: Aircraft with Critical HPC Issue" -ForegroundColor Yellow
Write-Host "Aircraft: VT-DEMO1" -ForegroundColor White
Write-Host "`nComponent Health:" -ForegroundColor Cyan
Write-Host "  High Pressure Compressor (JASC 7230)" -ForegroundColor Red
Write-Host "    ATA: TURBINE ENGINE COMPRESSOR SECTION" -ForegroundColor Gray
Write-Host "    Health Score: 0.25" -ForegroundColor Red
Write-Host "    Status: CRITICAL" -ForegroundColor Red
Write-Host "    Priority: P1 - URGENT" -ForegroundColor Red
Write-Host "`n  Maintenance Recommendation:" -ForegroundColor Yellow
Write-Host "    Action: IMMEDIATE INSPECTION REQUIRED - Ground aircraft until resolved" -ForegroundColor Red
Write-Host "    Top Concerns:" -ForegroundColor Yellow
Write-Host "      - HPC Outlet Temperature: 3.2% deviation (critical)" -ForegroundColor Red
Write-Host "      - HPC Outlet Pressure: 2.8% deviation (concerning)" -ForegroundColor Yellow
Write-Host "      - HPC Static Pressure: 1.9% deviation (elevated)" -ForegroundColor Yellow

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "`nScenario 2: Aircraft with Multiple Component Issues" -ForegroundColor Yellow
Write-Host "Aircraft: VT-DEMO2" -ForegroundColor White

Write-Host "`nComponent Health:" -ForegroundColor Cyan

Write-Host "`n  [P2 - High] Combustor (JASC 7240)" -ForegroundColor Yellow
Write-Host "    ATA: TURBINE ENGINE COMBUSTION SECTION" -ForegroundColor Gray
Write-Host "    Health Score: 0.62" -ForegroundColor Yellow
Write-Host "    Status: MAINTENANCE_REQUIRED" -ForegroundColor Yellow
Write-Host "    Action: Schedule maintenance within next 10 flight cycles" -ForegroundColor Yellow
Write-Host "    Top Concerns:" -ForegroundColor Yellow
Write-Host "      - Fuel Flow Ratio: 2.1% deviation (concerning)" -ForegroundColor Yellow
Write-Host "      - Burner Fuel-Air Ratio: 1.8% deviation (elevated)" -ForegroundColor Yellow

Write-Host "`n  [P3 - Medium] High Pressure Turbine (JASC 7250)" -ForegroundColor White
Write-Host "    ATA: TURBINE SECTION" -ForegroundColor Gray
Write-Host "    Health Score: 0.78" -ForegroundColor White
Write-Host "    Status: ELEVATED" -ForegroundColor White
Write-Host "    Action: Monitor closely - Schedule inspection within 50 flight cycles" -ForegroundColor White
Write-Host "    Top Concerns:" -ForegroundColor Yellow
Write-Host "      - HPT Coolant Bleed: 1.6% deviation (elevated)" -ForegroundColor Yellow

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "`nScenario 3: Aircraft with Fan System Issue" -ForegroundColor Yellow
Write-Host "Aircraft: VT-DEMO3" -ForegroundColor White

Write-Host "`nComponent Health:" -ForegroundColor Cyan
Write-Host "  [P2 - High] Fan System (JASC 7220)" -ForegroundColor Yellow
Write-Host "    ATA: TURBINE ENGINE AIR INLET SECTION" -ForegroundColor Gray
Write-Host "    Health Score: 0.55" -ForegroundColor Yellow
Write-Host "    Status: MAINTENANCE_REQUIRED" -ForegroundColor Yellow
Write-Host "    Action: Schedule maintenance within next 10 flight cycles" -ForegroundColor Yellow
Write-Host "    Top Concerns:" -ForegroundColor Yellow
Write-Host "      - Physical Fan Speed: 2.3% deviation (concerning)" -ForegroundColor Yellow
Write-Host "      - Corrected Fan Speed: 2.0% deviation (concerning)" -ForegroundColor Yellow
Write-Host "      - Fan Inlet Temperature: 1.5% deviation (elevated)" -ForegroundColor Yellow

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "`nScenario 4: Multi-Component Critical Situation" -ForegroundColor Yellow
Write-Host "Aircraft: VT-DEMO4" -ForegroundColor White

Write-Host "`nComponent Health:" -ForegroundColor Cyan

Write-Host "`n  [P1 - URGENT] High Pressure Compressor (JASC 7230)" -ForegroundColor Red
Write-Host "    ATA: TURBINE ENGINE COMPRESSOR SECTION" -ForegroundColor Gray
Write-Host "    Health Score: 0.28" -ForegroundColor Red
Write-Host "    Status: CRITICAL" -ForegroundColor Red
Write-Host "    Action: IMMEDIATE INSPECTION REQUIRED - Ground aircraft until resolved" -ForegroundColor Red
Write-Host "    Affected Sensors: 2 critical, 1 concerning" -ForegroundColor Red

Write-Host "`n  [P1 - URGENT] Low Pressure Turbine (JASC 7250)" -ForegroundColor Red
Write-Host "    ATA: TURBINE SECTION" -ForegroundColor Gray
Write-Host "    Health Score: 0.32" -ForegroundColor Red
Write-Host "    Status: CRITICAL" -ForegroundColor Red
Write-Host "    Action: IMMEDIATE INSPECTION REQUIRED - Ground aircraft until resolved" -ForegroundColor Red
Write-Host "    Affected Sensors: 1 critical, 1 concerning" -ForegroundColor Red

Write-Host "`n  [P2 - High] Combustor (JASC 7240)" -ForegroundColor Yellow
Write-Host "    ATA: TURBINE ENGINE COMBUSTION SECTION" -ForegroundColor Gray
Write-Host "    Health Score: 0.58" -ForegroundColor Yellow
Write-Host "    Status: MAINTENANCE_REQUIRED" -ForegroundColor Yellow
Write-Host "    Action: Schedule maintenance within next 10 flight cycles" -ForegroundColor Yellow

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Summary of Demo Scenarios" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "`nJASC/ATA Code Reference:" -ForegroundColor Yellow
Write-Host "  7220 - TURBINE ENGINE AIR INLET SECTION (Fan)" -ForegroundColor White
Write-Host "  7230 - TURBINE ENGINE COMPRESSOR SECTION (HPC)" -ForegroundColor White
Write-Host "  7240 - TURBINE ENGINE COMBUSTION SECTION (Combustor)" -ForegroundColor White
Write-Host "  7250 - TURBINE SECTION (HPT/LPT)" -ForegroundColor White

Write-Host "`nPriority Levels:" -ForegroundColor Yellow
Write-Host "  P1 - URGENT: Immediate action required, ground aircraft" -ForegroundColor Red
Write-Host "  P2 - High: Schedule maintenance within 10 cycles" -ForegroundColor Yellow
Write-Host "  P3 - Medium: Schedule inspection within 50 cycles" -ForegroundColor White
Write-Host "  P4 - Low: Continue normal operations" -ForegroundColor Green

Write-Host "`nNote: These are simulated scenarios for demonstration." -ForegroundColor Gray
Write-Host "Your actual aircraft (VT-HKC, VT-KKJ, etc.) are showing healthy status." -ForegroundColor Gray
