# TITAN DRIVE X1 — Software Requirements Specification

## Software requirements

| ID | Title | Requirement | Verification test |
|---|---|---|---|
| SW-001 | Modèle moteur | Modèle électromécanique intègre par RK4 avec paramètres SI. | `test_rk4_finite` |
| SW-002 | PI numérique | PI avec saturation et anti-windup par intégration conditionnelle. | `test_pi_anti_windup` |
| SW-003 | Filtres | Filtres du premier ordre pour courant et vitesse. | `test_filter_converges` |
| SW-004 | Défauts | Verrouillage déterministe des défauts et temporisations CAN/blocage. | `test_fault_thresholds` |
| SW-005 | Embedded C | Compilation portable GCC avec avertissements traités comme erreurs. | `test_c_unit_executable` |
| SW-006 | SIL | Comparaison du C compilé au contrôleur Python sur le même plant. | `test_sil_execution` |
| SW-007 | CAN DBC | Huit messages DBC avec aller-retour sur bus virtuel isolé. | `test_can_virtual_roundtrip` |
| SW-008 | Robustesse | Au moins 100 réalisations Monte-Carlo et 30 cas de sensibilité. | `test_monte_carlo_count` |
| SW-009 | IA | Séparation des trajectoires sources entre train et test. | `test_ai_group_separation` |
| SW-010 | Dashboard | Interface HTML autonome avec mode SIMULATION / SIL et données réelles. | `test_dashboard_contains_real_mode_and_data` |
| SW-011 | Capteurs virtuels | Modèles ADC 12 bits et encodeur incrémental. | `test_adc_resolution` |
| SW-012 | Énergie | Indicateurs d’énergie et bilan électrique en régime établi. | `test_energy_balance_steady` |
| SW-013 | Interopérabilité C/DBC | Codec C aligné sur le DBC avec tests croisés cantools, valeurs signées et limites. | `test_can_c_interop` |

## Verification basis

MIL/SIL results apply to the simulated plant and to the host-compiled C controller. Each requirement above is traced to an executable test in `validation/test_validation.py`.
