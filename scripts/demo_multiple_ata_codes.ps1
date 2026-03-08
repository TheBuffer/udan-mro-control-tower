# Demo: Aircraft with Multiple ATA Code Issues

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Multiple ATA Codes Demo" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`nScenario: Aircraft VT-DEMO5 with 3 Different ATA Code Issues" -ForegroundColor Yellow
Write-Host "`nAffected ATA Codes Summary:" -ForegroundColor Cyan
Write-Host "  1. JASC 7220 - TURBINE ENGINE AIR INLET SECTION" -ForegroundColor Yellow
Write-Host "     Component: Fan System" -ForegroundColor White
Write-Host "     Status: MAINTENANCE_REQUIRED (P2 - High)" -ForegroundColor Yellow
Write-Host "`n  2. JASC 7230 - TURBINE ENGINE COMPRESSOR SECTION" -ForegroundColor Red
Write-Host "     Component: High Pressure Compressor" -ForegroundColor White
Write-Host "     Status: CRITICAL (P1 - URGENT)" -ForegroundColor Red
Write-Host "`n  3. JASC 7240 - TURBINE ENGINE COMBUSTION SECTION" -ForegroundColor Yellow
Write-Host "     Component: Combustor" -ForegroundColor White
Write-Host "     Status: ELEVATED (P3 - Medium)" -ForegroundColor White

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Detailed Component Health" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`n[P1 - URGENT] High Pressure Compressor (JASC 7230)" -ForegroundColor Red
Write-Host "  ATA: TURBINE ENGINE COMPRESSOR SECTION" -ForegroundColor Gray
Write-Host "  Health Score: 0.28" -ForegroundColor Red
Write-Host "  Action: IMMEDIATE INSPECTION REQUIRED - Ground aircraft" -ForegroundColor Red
Write-Host "  Affected Sensors:" -ForegroundColor Yellow
Write-Host "    - HPC Outlet Temperature: 3.1% deviation (critical)" -ForegroundColor Red
Write-Host "    - HPC Outlet Pressure: 2.7% deviation (concerning)" -ForegroundColor Yellow

Write-Host "`n[P2 - High] Fan System (JASC 7220)" -ForegroundColor Yellow
Write-Host "  ATA: TURBINE ENGINE AIR INLET SECTION" -ForegroundColor Gray
Write-Host "  Health Score: 0.62" -ForegroundColor Yellow
Write-Host "  Action: Schedule maintenance within next 10 flight cycles" -ForegroundColor Yellow
Write-Host "  Affected Sensors:" -ForegroundColor Yellow
Write-Host "    - Physical Fan Speed: 2.2% deviation (concerning)" -ForegroundColor Yellow
Write-Host "    - Corrected Fan Speed: 1.9% deviation (elevated)" -ForegroundColor Yellow

Write-Host "`n[P3 - Medium] Combustor (JASC 7240)" -ForegroundColor White
Write-Host "  ATA: TURBINE ENGINE COMBUSTION SECTION" -ForegroundColor Gray
Write-Host "  Health Score: 0.78" -ForegroundColor White
Write-Host "  Action: Monitor closely - Schedule inspection within 50 cycles" -ForegroundColor White
Write-Host "  Affected Sensors:" -ForegroundColor Yellow
Write-Host "    - Fuel Flow Ratio: 1.7% deviation (elevated)" -ForegroundColor Yellow

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Scenario: Aircraft VT-DEMO6 with Same ATA Code, Multiple Components" -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`nAffected ATA Codes Summary:" -ForegroundColor Cyan
Write-Host "  1. JASC 7250 - TURBINE SECTION" -ForegroundColor Red
Write-Host "     Components: High Pressure Turbine, Low Pressure Turbine" -ForegroundColor White
Write-Host "     Status: CRITICAL (P1 - URGENT)" -ForegroundColor Red
Write-Host "     Note: Multiple turbine components affected under same ATA code" -ForegroundColor Gray

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Detailed Component Health" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`n[P1 - URGENT] High Pressure Turbine (JASC 7250)" -ForegroundColor Red
Write-Host "  ATA: TURBINE SECTION" -ForegroundColor Gray
Write-Host "  Health Score: 0.32" -ForegroundColor Red
Write-Host "  Action: IMMEDIATE INSPECTION REQUIRED" -ForegroundColor Red
Write-Host "  Affected Sensors:" -ForegroundColor Yellow
Write-Host "    - HPT Coolant Bleed: 2.8% deviation (critical)" -ForegroundColor Red

Write-Host "`n[P1 - URGENT] Low Pressure Turbine (JASC 7250)" -ForegroundColor Red
Write-Host "  ATA: TURBINE SECTION" -ForegroundColor Gray
Write-Host "  Health Score: 0.35" -ForegroundColor Red
Write-Host "  Action: IMMEDIATE INSPECTION REQUIRED" -ForegroundColor Red
Write-Host "  Affected Sensors:" -ForegroundColor Yellow
Write-Host "    - LPT Outlet Temperature: 2.6% deviation (critical)" -ForegroundColor Red
Write-Host "    - LPT Coolant Bleed: 2.1% deviation (concerning)" -ForegroundColor Yellow

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Summary" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`nKey Points:" -ForegroundColor Yellow
Write-Host "  - Aircraft can have multiple ATA codes affected simultaneously" -ForegroundColor White
Write-Host "  - Each component gets its own JASC/ATA code assignment" -ForegroundColor White
Write-Host "  - Multiple components can share the same ATA code (e.g., HPT & LPT both use 7250)" -ForegroundColor White
Write-Host "  - System tracks all affected ATA codes for maintenance planning" -ForegroundColor White
Write-Host "  - Priority is determined by most critical component status" -ForegroundColor White

Write-Host "`nATA Code Reference:" -ForegroundColor Yellow
Write-Host "  7220 - Air Inlet Section (Fan)" -ForegroundColor White
Write-Host "  7230 - Compressor Section (HPC)" -ForegroundColor White
Write-Host "  7240 - Combustion Section (Combustor)" -ForegroundColor White
Write-Host "  7250 - Turbine Section (HPT/LPT)" -ForegroundColor White
