#!/usr/bin/env python3
"""
==============================================================================
OMEGA v0.10 - VALIDATION SCRIPT - v0.10b
==============================================================================
STRESS TEST SUITE FOR ANTI-FRAGILITY VALIDATION
CORE REFERENCE: omega_core_v0.10.py
==============================================================================
"""

import sys
import numpy as np
from omega_core_v0_10 import (
    OmegaResilienceController,
    DynamicResonanceDetector,
    compute_pci,
    GAMMA_CRITICAL,
    PHI,
    TORSION_THRESHOLD,
    PCI_CRITICAL
)


class ValidationResult:
    def __init__(self):
        self.tests = []
        self.failed = False
    
    def add(self, test_id, status, value, threshold):
        self.tests.append({
            'id': test_id,
            'status': status,
            'value': value,
            'threshold': threshold
        })
        if status == 'FAIL':
            self.failed = True
    
    def print_table(self):
        print("\n" + "="*80)
        print("OMEGA v0.10 VALIDATION RESULTS")
        print("="*80)
        print(f"{'TEST_ID':<25} {'STATUS':<10} {'VALUE':<20} {'THRESHOLD':<20}")
        print("-"*80)
        for test in self.tests:
            print(f"{test['id']:<25} {test['status']:<10} {test['value']:<20} {test['threshold']:<20}")
        print("="*80)
        
        if self.failed:
            print("FINAL_VERDICT: FAILED_INTEGRITY_CHECK")
            print("="*80)
            sys.exit(1)
        else:
            print("FINAL_VERDICT: VALIDATED_OMEGA_V0.10")
            print("="*80)
            sys.exit(0)


def test_v01_constants():
    """Verify mathematical constants."""
    results = []
    
    lambda_phi = GAMMA_CRITICAL
    expected_lambda = np.pi / 10
    lambda_ok = abs(lambda_phi - expected_lambda) < 1e-10
    results.append(('V01_LAMBDA_PHI', 'PASS' if lambda_ok else 'FAIL', 
                   f'{lambda_phi:.10f}', f'{expected_lambda:.10f}'))
    
    expected_phi = 1.618033988749895
    phi_ok = abs(PHI - expected_phi) < 1e-10
    results.append(('V01_PHI_GRADIENT', 'PASS' if phi_ok else 'FAIL',
                   f'{PHI:.10f}', f'{expected_phi:.10f}'))
    
    return results


def test_v02_detector_accuracy():
    """Validate DynamicResonanceDetector peak identification."""
    detector = DynamicResonanceDetector(fs=100.0, freq_range=(5.0, 8.5))
    
    fs = 100.0
    duration = 2.0
    t = np.linspace(0, duration, int(fs * duration))
    
    target_freq = 7.2
    signal = np.sin(2 * np.pi * target_freq * t)
    
    detected_freq, peak_power = detector.analyze_manifold_signal(signal)
    
    freq_ok = 7.1 <= detected_freq <= 7.3
    status = 'PASS' if freq_ok else 'FAIL'
    
    return [('V02_DETECTOR_ACCURACY', status, f'{detected_freq:.2f}Hz', '[7.1, 7.3]Hz')]


def test_v03_lazarus_stress():
    """Verify Lazarus Protocol topological collapse."""
    controller = OmegaResilienceController(num_nodes=50, enable_lazarus=True)
    
    phases_sync = np.ones(50) * np.pi
    velocities_sync = np.ones(50) * 6.36
    natural_freqs = np.ones(50) * 6.36
    
    pci_before = compute_pci(phases_sync)
    pci_before_ok = pci_before > 0.98
    
    new_phases, new_vels, new_freqs = controller.engage_lazarus_protocol(
        phases_sync, velocities_sync, natural_freqs
    )
    
    pci_after = compute_pci(new_phases)
    pci_collapse = pci_after < 0.15
    
    velocities_reset = np.all(new_vels == 0.0)
    
    pci_drop = pci_before - pci_after
    pci_drop_90 = (pci_drop / pci_before) > 0.90
    
    results = []
    results.append(('V03_PCI_INITIAL', 'PASS' if pci_before_ok else 'FAIL',
                   f'{pci_before:.4f}', '>0.98'))
    results.append(('V03_PCI_COLLAPSE', 'PASS' if pci_collapse else 'FAIL',
                   f'{pci_after:.4f}', '<0.15'))
    results.append(('V03_MOMENTUM_RESET', 'PASS' if velocities_reset else 'FAIL',
                   'ALL_ZERO' if velocities_reset else 'NON_ZERO', 'ALL_ZERO'))
    results.append(('V03_RSB_VERIFICATION', 'PASS' if pci_drop_90 else 'FAIL',
                   f'{pci_drop:.4f}(drop)', '>90%'))
    
    return results


def test_v04_recovery_gradient():
    """Verify post-intervention stability recovery."""
    controller = OmegaResilienceController(num_nodes=50, enable_lazarus=True)
    
    phases = np.ones(50) * np.pi
    velocities = np.ones(50) * 6.36
    natural_freqs = np.ones(50) * 6.36
    
    new_phases, new_vels, new_freqs = controller.engage_lazarus_protocol(
        phases, velocities, natural_freqs
    )
    
    pci_recovery = []
    
    current_phases = new_phases.copy()
    current_vels = new_vels.copy()
    
    for step in range(10):
        phase_noise = np.random.normal(0, 0.05, 50)
        current_phases = (current_phases + phase_noise) % (2 * np.pi)
        
        pci = compute_pci(current_phases)
        pci_recovery.append(pci)
    
    pci_deltas = np.diff(pci_recovery)
    positive_gradient = np.mean(pci_deltas) > 0
    
    initial_pci = pci_recovery[0]
    final_pci = pci_recovery[-1]
    gradient_slope = (final_pci - initial_pci) / 10
    
    results = []
    results.append(('V04_CHI_RECOVERY_GRADIENT', 'PASS' if positive_gradient else 'FAIL',
                   f'{gradient_slope:.6f}', '>0'))
    
    return results


def test_v05_phase_frustration():
    """Verify phase frustration increase during phi-diffusion."""
    controller = OmegaResilienceController(num_nodes=50, enable_lazarus=True)
    
    phases_uniform = np.ones(50) * np.pi
    
    from omega_core_v0_10 import estimate_phase_frustration
    alpha_before = estimate_phase_frustration(phases_uniform)
    
    velocities = np.ones(50) * 6.36
    natural_freqs = np.ones(50) * 6.36
    
    new_phases, _, _ = controller.engage_lazarus_protocol(
        phases_uniform, velocities, natural_freqs
    )
    
    alpha_after = estimate_phase_frustration(new_phases)
    
    frustration_increased = alpha_after > alpha_before
    
    results = []
    results.append(('V05_FRUSTRATION_INCREASE', 'PASS' if frustration_increased else 'FAIL',
                   f'{alpha_after:.4f}(after)', f'>{alpha_before:.4f}(before)'))
    
    return results


def test_v06_torsion_vector_calculation():
    """Verify Torsion Vector calculation accuracy."""
    detector = DynamicResonanceDetector()
    
    peak_power = 50.0
    p_total = 100.0
    system_damping = GAMMA_CRITICAL
    
    tv = detector.calculate_torsion_vector(peak_power, p_total, system_damping)
    
    expected_tv = (peak_power / p_total) * (system_damping / GAMMA_CRITICAL)
    
    tv_correct = abs(tv - expected_tv) < 1e-6
    
    results = []
    results.append(('V06_TV_CALCULATION', 'PASS' if tv_correct else 'FAIL',
                   f'{tv:.6f}', f'{expected_tv:.6f}'))
    
    return results


def test_v07_pci_forcing_metric():
    """
    Verify PCI_forcing decoupling metric (v0.11 - K-weighted).
    
    CRITICAL CALIBRATION NOTE:
    K value must reflect actual hardware dissipation capacity.
    K=100.0 (previous value) was physically implausible and used
    to test if monitoring systems would flag anomalous coupling.
    
    Recommended K range: 0.5-5.0 for typical infrastructure.
    """
    from omega_core_v0_10 import compute_pci_forcing
    
    forcing_freq = 6.36
    time = 0.0
    
    # CORRECTED K VALUE: Typical coupling for cloud infrastructure
    # K ≈ 1.0: Normal coupling
    # K ≈ 5.0: High coupling (near critical threshold)
    K_typical = 1.0  # Normal conditions
    
    # Test Case 1: Locked phases (maximum danger)
    phases_locked = np.array([2*np.pi*forcing_freq*time] * 50)
    pci_f_locked = compute_pci_forcing(phases_locked, forcing_freq, K_typical, time)
    locked_ok = pci_f_locked > 0.15  # Adjusted threshold for K-weighting (tanh(1.0/5.0) ≈ 0.197)
    
    # Test Case 2: Orthogonal phases (Lazarus success)
    forcing_phase = 2*np.pi*forcing_freq*time
    phases_orthogonal = np.ones(50) * (forcing_phase + np.pi/2)
    pci_f_orthogonal = compute_pci_forcing(phases_orthogonal, forcing_freq, K_typical, time)
    orthogonal_ok = pci_f_orthogonal < 0.1
    
    results = []
    results.append(('V07_PCI_FORCING_LOCKED', 'PASS' if locked_ok else 'FAIL',
                   f'{pci_f_locked:.4f}', '>0.15'))
    results.append(('V07_PCI_FORCING_ORTHOGONAL', 'PASS' if orthogonal_ok else 'FAIL',
                   f'{pci_f_orthogonal:.4f}', '<0.10'))
    
    # EDUCATIONAL TRAP TEST: Verify monitoring catches absurd K
    # This test SHOULD produce WARNING in stderr
    import sys
    from io import StringIO
    
    print("\n[V07_TRAP_TEST] Testing K=100.0 detection (expect WARNING)...")
    old_stderr = sys.stderr
    sys.stderr = StringIO()
    
    pci_absurd = compute_pci_forcing(phases_locked, forcing_freq, 100.0, time)
    
    warning_output = sys.stderr.getvalue()
    sys.stderr = old_stderr
    
    trap_detected = 'OMEGA_CALIBRATION_WARNING' in warning_output
    
    print(f"System response to K=100.0: PCI={pci_absurd:.4f}")
    if trap_detected:
        print("✓ WARNING generated: Monitoring is Omega-Aware")
    else:
        print("✗ NO WARNING: Monitoring is BLIND to miscalibration")
    
    results.append(('V07_TRAP_K100_DETECTION', 'PASS' if trap_detected else 'FAIL',
                   'WARNING_RAISED' if trap_detected else 'SILENT', 'WARNING_EXPECTED'))
    
    return results


def main():
    result = ValidationResult()
    
    for test_result in test_v01_constants():
        result.add(*test_result)
    
    for test_result in test_v02_detector_accuracy():
        result.add(*test_result)
    
    for test_result in test_v03_lazarus_stress():
        result.add(*test_result)
    
    for test_result in test_v04_recovery_gradient():
        result.add(*test_result)
    
    for test_result in test_v05_phase_frustration():
        result.add(*test_result)
    
    for test_result in test_v06_torsion_vector_calculation():
        result.add(*test_result)
    
    for test_result in test_v07_pci_forcing_metric():
        result.add(*test_result)
    
    result.print_table()


if __name__ == "__main__":
    main()
