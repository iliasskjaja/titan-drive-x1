# TITAN DRIVE X1 — AMDEC

**Document de conception — analyse des modes de défaillance du variateur 24 V / 120 W.**

Les notes S/O/D sont des estimations de conception ; RPN = S × O × D. Les preuves sont indiquées ligne par ligne.

| ID | Mode | S | O | D | RPN | Action | Statut |
|---|---|---:|---:|---:|---:|---|---|
| F-01 | Tension trop basse | 7 | 4 | 3 | 84 | Seuil ADC 16 V + verrouillage logicielle | Simulé — SIM06/SIM18 |
| F-02 | Tension trop élevée | 9 | 3 | 3 | 81 | TVS 33 V + seuil 28 V + revue énergie | Revue de conception |
| F-03 | Surintensité | 9 | 4 | 2 | 72 | Limite 5 A, latch 6 A, arrêt matériel indépendant | Simulé — SIM16/SIM20 |
| F-04 | Shoot-through | 10 | 2 | 4 | 80 | Dead-time driver + revue PCB + oscilloscope | Revue de conception |
| F-05 | Perte de mesure | 9 | 3 | 2 | 54 | Indicateur capteur + latch + arrêt | Simulé — SIM15 |
| F-06 | Erreur de gain/décalage | 6 | 4 | 4 | 96 | Calibration et mesure de référence | Revue de conception |
| F-07 | Perte du signal | 8 | 3 | 2 | 48 | Indicateur encodeur + latch | Simulé — SIM22 |
| F-08 | Quantification excessive | 5 | 4 | 4 | 80 | 1000 PPR x4, 1 kHz — validate on target | Simulé — SIM12 |
| F-09 | Surchauffe moteur/MOSFET | 9 | 3 | 3 | 81 | NTC + seuil 85 °C + thermal review | Simulé — SIM17 |
| F-10 | Perte heartbeat | 8 | 3 | 3 | 72 | Timeout 100 ms + latch | Bus virtuel PASS |
| F-11 | Mauvais format DBC | 8 | 2 | 2 | 32 | Codec C aligné + 10 interop checks | HOST PASS — no vehicle connected |
| F-12 | Telemetry corruption | 4 | 4 | 4 | 64 | 115200 baud + resolve pinout | Revue de conception |
| F-13 | Windup PI | 7 | 3 | 3 | 63 | Conditional integration + saturation tests | PASS — unit and SIM tests |
| F-14 | Paramètre inertia incorrect | 6 | 4 | 3 | 72 | Original J baseline + adapted J documented | Simulé — comparaison d’inerties |
| F-15 | Fausse confiance | 8 | 5 | 4 | 160 | AI supplementary only; deterministic faults authoritative | Données simulées |
| F-16 | Retour analogique bruité | 7 | 3 | 4 | 84 | Kelvin + zone analogique + DRC | Revue de conception |
| F-17 | Arrêt uniquement logiciel | 9 | 3 | 4 | 108 | Indépendant hardware stop required | Revue de conception |
| F-18 | Perte de traçabilité | 8 | 3 | 2 | 48 | Artefacts CSV, JSON et journaux conservés | Documenté |

## Priorités avant tout prototype

1. Faire valider l’arrêt matériel indépendant et le temps mort du pont en H.
2. Calibrer les capteurs et tester les protections sur banc à courant limité.
3. Réaliser CAN physique, mesures thermiques et EMC.
4. Terminer le schéma KiCad, ERC/DRC et la revue du plan de broches.
