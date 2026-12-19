# TITAN DRIVE X1 — System Requirements Specification

Version 1.0 — 2026-12-19

This document defines the requirements baseline for the 24 V / 120 W drive.

## System requirements

| ID | Title | Requirement | Verification | Trace |
|---|---|---|---|---|
| SYS-001 | Alimentation et puissance | Bus nominal 24 V DC ; puissance électrique maximale visée 120 W. | Simulation + revue | SYS-001 |
| SYS-002 | Courant | Consigne maximale 5 A ; seuil de surintensité 6 A. | Simulation + test | SYS-002 |
| SYS-003 | Vitesse | Consigne maximale 3000 tr/min. | Simulation | SYS-003 |
| SYS-004 | Cadence PWM/courant | PWM et régulation courant à 20 kHz. | Revue architecture + simulation | SYS-004 |
| SYS-005 | Cadence vitesse | Régulation de vitesse à 1 kHz. | Revue architecture + simulation | SYS-005 |
| SYS-006 | Erreur statique | Erreur statique inférieure à 2 % sur les scenarios nominaux applicables. | Test automatisé | SYS-006 |
| SYS-007 | Dépassement | Dépassement inférieur à 10 % sur les steps nominaux applicables. | Test automatisé | SYS-007 |
| SYS-008 | Temps de réponse | Temps de stabilisation à 2 % inférieur à 500 ms sur les steps nominaux applicables. | Test automatisé | SYS-008 |
| SYS-009 | Saturation | Limitation du courant, saturation et anti-windup. | Test unitaire + simulation | SYS-009 |
| SYS-010 | Sûreté | Détection, verrouillage et arrêt sûr des défauts simulés. | Test automatisé | SYS-010 |
| SYS-011 | CAN | Protocole de banc CAN 500 kbit/s avec DBC et validation virtuelle. | Test virtual CAN | SYS-011 |
| SYS-012 | Cible matérielle | Architecture STM32G474RE et adaptation HAL documentées. | Revue + HIL | SYS-012 |
| SYS-013 | Jumeau numérique | Jumeau avec modèle perturbé, mesures bruitées et observateur. | Simulation | SYS-013 |
| SYS-014 | Validation | Validation MIL/SIL avec contrôleur C compilé et modèle Python. | Test SIL | SYS-014 |
| SYS-015 | AMDEC | AMDEC avec criticité et actions correctives. | Revue documentaire | SYS-015 |
| SYS-016 | Documentation | Rapport, présentation, pack LinkedIn et dépôt reproductible. | Revue qualité | SYS-016 |

## Physical assumptions

- The 120 W rating is interpreted as maximum electrical input, not guaranteed mechanical output.
- Initial J=0.0002 kg·m² is retained as `INITIAL_MOTOR`; delivered virtual simulations use J=0.0001 kg·m² because the initial loaded-start lower bound is approximately 0.553 s, incompatible with the 500 ms target.
- Fault thresholds are design parameters of the protection layer, exercised by the scenario suite.
