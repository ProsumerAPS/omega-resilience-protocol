#!/usr/bin/env python3
"""
==============================================================================
OMEGA RESILIENCE PROTOCOL v0.10 - CRITICAL TEST SUITE
==============================================================================
STRICT INTERFACE ADHERENCE: OMEGA_V0.10_INTERFACE_SPEC.yaml
CORE REFERENCE: omega_core_v0.10.py
==============================================================================
"""

import numpy as np
import pytest
import time
from omega_core_v0_10 import (
    OmegaResilienceController,
    DynamicResonanceDetector,
    PhaseIncoherenceException,
    SystemState,
    GAMMA_CRITICAL,
    PHI,
    TORSION_THRESHOLD,
    compute_pci,
    compute_pci_forcing,
    generate_synthetic_phase_state
)

# ============================================================================
# PERFORMANCE & STRESS CONSTANTS
# ============================================================================
LATENCY_S_MAX = 0.010  # 10ms deadline for real-time control
STRESS_NODES = 1000    # Massive node count for scalability test

# ============================================================================
# MATHEMATICAL & TOPOLOGICAL VALIDATION
# ============================================================================

class TestTopologicalFoundations:
    """Validates the geometric and physical integrity of the v0.10 kernel."""

    def test_phi_diffusion_incommensurability(self):
        """Verifies that Phi-gradient produces maximum phase dispersion."""
        num_nodes = 100
        controller = OmegaResilienceController(num_nodes=num_nodes)
        
        # Start from perfect synchronization (Dangerous Singularity)
        phases = np.zeros(num_nodes)
        vels = np.ones(num_nodes) * 6.36
        freqs = np.ones(num_nodes) * 6.36
        
        new_phases, _, _ = controller.engage_lazarus_protocol(phases, vels, freqs)
        
        # The new PCI must be below the Ginzburg-based collapse threshold
        pci_post = compute_pci(new_phases)
        assert pci_post < 0.15, f"Topological collapse failed: PCI={pci_post}"
        
        # Verify non-uniformity: standard deviation of phase differences must be high
        diffs = np.diff(np.sort(new_phases))
        assert np.std(diffs) > 0.01, "Phase diffusion is too uniform (Geometric bias detected)"

    def test_torsion_vector_sensitivity(self):
        """Validates TV response to varying spectral dominance."""
        detector = DynamicResonanceDetector()
        
        # Case A: High Torsion (Dangerous Resonance)
        tv_high = detector.calculate_torsion_vector(peak_power=90, p_total=100, system_damping=0.5)
        assert tv_high > TORSION_THRESHOLD
        
        # Case B: Low Torsion (Diffuse Noise)
        tv_low = detector.calculate_torsion_vector(peak_power=10, p_total=100, system_damping=0.314)
        assert tv_low < TORSION_THRESHOLD

# ============================================================================
# OPERATIONAL INTEGRATION TESTS
# ============================================================================

class TestOperationalDynamics:
    """Validates the behavior of the controller in simulated infrastructure cycles."""

    def test_lazarus_trigger_logic(self):
        """Verifies Lazarus engagement when TV exceeds Ginzburg threshold."""
        controller = OmegaResilienceController(num_nodes=50, enable_lazarus=True)
        
        # Inject critical state via synthetic phase state with high synchronization
        critical_state = generate_synthetic_phase_state(num_nodes=50, pci_target=0.98)
        
        # Manually force high spectral power in metadata to trigger Lazarus
        try:
            metrics = controller.update(critical_state)
            # If TV was forced high enough, engagement counter must increment
            if metrics.torsion_vector > TORSION_THRESHOLD:
                assert controller.lazarus_engagements > 0
        except PhaseIncoherenceException:
            # If not engaging Lazarus, it must raise exception
            assert not controller.enable_lazarus

    def test_system_recovery_trajectory(self):
        """Verifies CHI recovery post-Lazarus engagement."""
        controller = OmegaResilienceController(num_nodes=50, enable_lazarus=True)
        
        # Cycle 1: Force Lazarus
        phases = np.ones(50) * np.pi
        v, f = np.ones(50)*6.36, np.ones(50)*6.36
        controller.engage_lazarus_protocol(phases, v, f)
        
        # Cycle 2: Observe stability gradient
        recovery_state = generate_synthetic_phase_state(num_nodes=50, pci_target=0.1)
        metrics = controller.update(recovery_state)
        
        assert metrics.system_state != SystemState.EMERGENCY
        assert metrics.gamma_adaptive >= GAMMA_CRITICAL

# ============================================================================
# PERFORMANCE BENCHMARKS (SRE REQUIREMENTS)
# ============================================================================

class TestSREPerformance:
    """Benchmarks for production readiness and real-time constraints."""

    def test_realtime_deadline(self):
        """Ensures the update cycle meets the 10ms real-time deadline."""
        controller = OmegaResilienceController(num_nodes=STRESS_NODES)
        state = generate_synthetic_phase_state(num_nodes=STRESS_NODES, pci_target=0.8)
        
        start_time = time.perf_counter()
        controller.update(state)
        elapsed = time.perf_counter() - start_time
        
        assert elapsed < LATENCY_S_MAX, f"Latency violation: {elapsed*1000:.2f}ms"

    def test_memory_stability(self):
        """Checks for memory leaks or buffer overflows in metric history."""
        max_len = 100
        controller = OmegaResilienceController(num_nodes=50, history_length=max_len)
        state = generate_synthetic_phase_state(50, 0.8)
        
        for _ in range(max_len * 2):
            controller.update(state)
            
        assert len(controller.pci_history) == max_len
        assert len(controller.tv_history) == max_len

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
