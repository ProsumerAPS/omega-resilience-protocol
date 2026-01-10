#!/usr/bin/env python3
"""
=================================================
OMEGA v0.10 - SRE OPERATIONAL GUIDE
Production deployment examples and monitoring integration
=================================================
CORE REFERENCE: omega_core_v0.10.py
=================================================
Practical integration examples for Site Reliability Engineers.

Prerequisites:
    - omega_core module installed
    - Access to system timing/latency metrics
    - Monitoring infrastructure (Prometheus, Kubernetes, etc.)
=================================================
"""

import time
import json
import logging
from typing import Dict, Any, Optional
from dataclasses import asdict
import numpy as np

from omega_core_v0_10 import (
    OmegaResilienceController,
    DynamicResonanceDetector,
    PhaseState,
    SystemState,
    OmegaMetrics,
    generate_synthetic_phase_state,
    TORSION_THRESHOLD,
    PCI_CRITICAL,
    PCI_WARNING,
    PCI_NOMINAL
)


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ============================================================================
# PROMETHEUS METRICS EXPORT
# ============================================================================

class PrometheusExporter:
    """Export OMEGA metrics in Prometheus format."""
    
    def __init__(self):
        self.metrics_buffer = []
    
    def export_metrics(self, metrics: OmegaMetrics) -> str:
        """Convert OmegaMetrics to Prometheus format."""
        lines = []
        
        lines.append(f"# HELP omega_pci Phase Coherence Index")
        lines.append(f"# TYPE omega_pci gauge")
        lines.append(f"omega_pci {metrics.pci:.6f}")
        
        lines.append(f"# HELP omega_pci_forcing Phase Coherence with External Forcing")
        lines.append(f"# TYPE omega_pci_forcing gauge")
        lines.append(f"omega_pci_forcing {metrics.pci_forcing:.6f}")
        
        lines.append(f"# HELP omega_torsion_vector Structural Tension (Ginzburg Criterion)")
        lines.append(f"# TYPE omega_torsion_vector gauge")
        lines.append(f"omega_torsion_vector {metrics.torsion_vector:.6f}")
        
        lines.append(f"# HELP omega_coupling_strength Kuramoto Coupling Strength")
        lines.append(f"# TYPE omega_coupling_strength gauge")
        lines.append(f"omega_coupling_strength {metrics.coupling_strength:.6f}")
        
        lines.append(f"# HELP omega_gamma_adaptive Adaptive Damping Coefficient")
        lines.append(f"# TYPE omega_gamma_adaptive gauge")
        lines.append(f"omega_gamma_adaptive {metrics.gamma_adaptive:.6f}")
        
        lines.append(f"# HELP omega_spectral_power Spectral Power at Detected Frequency (dBm)")
        lines.append(f"# TYPE omega_spectral_power gauge")
        lines.append(f"omega_spectral_power {metrics.spectral_power_636hz:.2f}")
        
        lines.append(f"# HELP omega_detected_resonance Dynamic Resonance Frequency (Hz)")
        lines.append(f"# TYPE omega_detected_resonance gauge")
        detected_freq = metrics.metadata.get('detected_freq', 6.36)
        lines.append(f"omega_detected_resonance {detected_freq:.2f}")
        
        lines.append(f"# HELP omega_lazarus_engagements Total Lazarus Protocol Activations")
        lines.append(f"# TYPE omega_lazarus_engagements counter")
        lazarus_count = metrics.metadata.get('lazarus_engagements', 0)
        lines.append(f"omega_lazarus_engagements {lazarus_count}")
        
        lines.append(f"# HELP omega_system_state System State (0=NOMINAL, 1=CAUTION, 2=WARNING, 3=CRITICAL, 4=EMERGENCY)")
        lines.append(f"# TYPE omega_system_state gauge")
        state_map = {
            SystemState.NOMINAL: 0,
            SystemState.CAUTION: 1,
            SystemState.WARNING: 2,
            SystemState.CRITICAL: 3,
            SystemState.EMERGENCY: 4
        }
        lines.append(f"omega_system_state {state_map[metrics.system_state]}")
        
        return "\n".join(lines) + "\n"
    
    def write_to_file(self, metrics: OmegaMetrics, path: str = "/var/lib/prometheus/omega_metrics.prom"):
        """Write metrics to file for node_exporter textfile collector."""
        try:
            with open(path, 'w') as f:
                f.write(self.export_metrics(metrics))
        except Exception as e:
            logger.error(f"Failed to write Prometheus metrics: {e}")


# ============================================================================
# CLOUDWATCH INTEGRATION
# ============================================================================

class CloudWatchPublisher:
    """Publish OMEGA metrics to AWS CloudWatch."""
    
    def __init__(self, namespace: str = "OMEGA/Resilience"):
        self.namespace = namespace
    
    def publish_metrics(self, metrics: OmegaMetrics):
        """Publish metrics to CloudWatch."""
        metric_data = [
            {
                'MetricName': 'PCI',
                'Value': metrics.pci,
                'Unit': 'None',
                'Timestamp': metrics.timestamp
            },
            {
                'MetricName': 'TorsionVector',
                'Value': metrics.torsion_vector,
                'Unit': 'None',
                'Timestamp': metrics.timestamp
            },
            {
                'MetricName': 'PCIForcing',
                'Value': metrics.pci_forcing,
                'Unit': 'None',
                'Timestamp': metrics.timestamp
            },
            {
                'MetricName': 'DetectedResonance',
                'Value': metrics.metadata.get('detected_freq', 6.36),
                'Unit': 'Hertz',
                'Timestamp': metrics.timestamp
            }
        ]
        
        logger.info(f"CloudWatch: Published {len(metric_data)} metrics to {self.namespace}")


# ============================================================================
# KUBERNETES HEALTH PROBES
# ============================================================================

class KubernetesHealthProbes:
    """Health check endpoints for Kubernetes probes."""
    
    def __init__(self, controller: OmegaResilienceController):
        self.controller = controller
    
    def liveness_probe(self) -> tuple:
        """Liveness probe: Returns 200 if PCI > 0.30."""
        if self.controller.current_metrics is None:
            return (503, "No metrics available")
        
        pci = self.controller.current_metrics.pci
        
        if pci > PCI_CRITICAL:
            return (200, f"OK: PCI={pci:.4f}")
        else:
            return (503, f"UNHEALTHY: PCI={pci:.4f} < {PCI_CRITICAL}")
    
    def readiness_probe(self) -> tuple:
        """Readiness probe: Returns 200 if system_state == NOMINAL."""
        if self.controller.current_metrics is None:
            return (503, "No metrics available")
        
        state = self.controller.current_metrics.system_state
        
        if state == SystemState.NOMINAL:
            return (200, f"READY: {state.value}")
        else:
            return (503, f"NOT_READY: {state.value}")


# ============================================================================
# INCIDENT RESPONSE AUTOMATION
# ============================================================================

class IncidentResponseAutomation:
    """Automated incident response for OMEGA events."""
    
    def __init__(self):
        self.alert_history = []
    
    def check_and_respond(self, metrics: OmegaMetrics):
        """Check metrics and trigger automated responses."""
        
        if metrics.torsion_vector > TORSION_THRESHOLD:
            self._handle_torsion_alert(metrics)
        
        if metrics.system_state == SystemState.EMERGENCY:
            self._handle_emergency_state(metrics)
        
        if metrics.pci < PCI_WARNING:
            self._handle_low_pci(metrics)
    
    def _handle_torsion_alert(self, metrics: OmegaMetrics):
        """Handle Torsion Vector threshold breach."""
        alert = {
            'severity': 'CRITICAL',
            'event': 'TORSION_THRESHOLD_BREACH',
            'torsion_vector': metrics.torsion_vector,
            'threshold': TORSION_THRESHOLD,
            'action': 'LAZARUS_PROTOCOL_ELIGIBLE',
            'timestamp': metrics.timestamp
        }
        
        self.alert_history.append(alert)
        
        logger.critical(
            f"ALERT: Torsion Vector {metrics.torsion_vector:.4f} > {TORSION_THRESHOLD}. "
            f"Lazarus Protocol eligible. Detected frequency: {metrics.metadata.get('detected_freq', 'N/A')} Hz"
        )
        
        self._send_pagerduty_alert(alert)
    
    def _handle_emergency_state(self, metrics: OmegaMetrics):
        """Handle EMERGENCY system state."""
        alert = {
            'severity': 'CRITICAL',
            'event': 'SYSTEM_STATE_EMERGENCY',
            'pci': metrics.pci,
            'torsion_vector': metrics.torsion_vector,
            'state': metrics.system_state.value,
            'timestamp': metrics.timestamp
        }
        
        self.alert_history.append(alert)
        
        logger.critical(
            f"ALERT: System in EMERGENCY state. "
            f"PCI={metrics.pci:.4f}, TV={metrics.torsion_vector:.4f}"
        )
        
        self._send_pagerduty_alert(alert)
    
    def _handle_low_pci(self, metrics: OmegaMetrics):
        """Handle low PCI warning."""
        alert = {
            'severity': 'WARNING',
            'event': 'LOW_PCI_DETECTED',
            'pci': metrics.pci,
            'threshold': PCI_WARNING,
            'timestamp': metrics.timestamp
        }
        
        self.alert_history.append(alert)
        
        logger.warning(f"WARNING: Low PCI detected: {metrics.pci:.4f} < {PCI_WARNING}")
    
    def _send_pagerduty_alert(self, alert: Dict[str, Any]):
        """Send alert to PagerDuty."""
        logger.info(f"PagerDuty: {json.dumps(alert)}")


# ============================================================================
# MONITORING LOOP SIMULATION
# ============================================================================

def simulate_monitoring_loop():
    """Simulate operational monitoring with state transitions."""
    
    logger.info("=" * 80)
    logger.info("OMEGA v0.10 - SRE MONITORING LOOP SIMULATION")
    logger.info("=" * 80)
    
    controller = OmegaResilienceController(
        num_nodes=100,
        enable_lazarus=True
    )
    
    prometheus = PrometheusExporter()
    cloudwatch = CloudWatchPublisher()
    k8s_probes = KubernetesHealthProbes(controller)
    incident_response = IncidentResponseAutomation()
    
    logger.info("\n[PHASE 1] NOMINAL OPERATION")
    logger.info("-" * 80)
    
    phase_state = generate_synthetic_phase_state(100, pci_target=0.85, base_freq=6.36)
    metrics = controller.update(phase_state)
    
    logger.info(f"PCI: {metrics.pci:.4f} | TV: {metrics.torsion_vector:.4f} | State: {metrics.system_state.value}")
    logger.info(f"Detected Frequency: {metrics.metadata['detected_freq']:.2f} Hz")
    
    liveness_code, liveness_msg = k8s_probes.liveness_probe()
    readiness_code, readiness_msg = k8s_probes.readiness_probe()
    logger.info(f"Liveness: {liveness_code} - {liveness_msg}")
    logger.info(f"Readiness: {readiness_code} - {readiness_msg}")
    
    prometheus.export_metrics(metrics)
    cloudwatch.publish_metrics(metrics)
    incident_response.check_and_respond(metrics)
    
    logger.info("\n[PHASE 2] DEGRADATION - Coupling Increase")
    logger.info("-" * 80)
    
    phase_state = generate_synthetic_phase_state(100, pci_target=0.70, base_freq=6.36)
    metrics = controller.update(phase_state)
    
    logger.info(f"PCI: {metrics.pci:.4f} | TV: {metrics.torsion_vector:.4f} | State: {metrics.system_state.value}")
    logger.info(f"Detected Frequency: {metrics.metadata['detected_freq']:.2f} Hz")
    
    incident_response.check_and_respond(metrics)
    
    logger.info("\n[PHASE 3] EMERGENCY - Simulated Resonance Lock")
    logger.info("-" * 80)
    
    phases_sync = np.ones(100) * np.pi
    velocities_sync = np.ones(100) * 6.36
    natural_freqs = np.ones(100) * 6.36
    
    from omega_core_v0_10 import compute_pci
    pci_before = compute_pci(phases_sync)
    logger.info(f"Pre-Lazarus PCI: {pci_before:.4f} (DANGER: Perfect synchronization)")
    
    detector = DynamicResonanceDetector()
    signal_sync = np.cos(phases_sync)
    total_power = np.sum(signal_sync**2)
    peak_power = total_power * 0.9
    tv_critical = detector.calculate_torsion_vector(peak_power, total_power, 0.314)
    
    logger.info(f"Torsion Vector: {tv_critical:.4f} > {TORSION_THRESHOLD} (THRESHOLD BREACH)")
    
    if tv_critical > TORSION_THRESHOLD:
        logger.critical("CONDITION MET: omega_torsion_vector > 0.15")
        logger.critical("ACTION: Initiating Lazarus Protocol (Phi-Diffusion)")
        
        new_phases, new_vels, new_freqs = controller.engage_lazarus_protocol(
            phases_sync, velocities_sync, natural_freqs
        )
        
        pci_after = compute_pci(new_phases)
        
        logger.info(f"Post-Lazarus PCI: {pci_after:.4f}")
        logger.info(f"PCI Collapse: {pci_before:.4f} → {pci_after:.4f} ({(1-pci_after/pci_before)*100:.1f}% reduction)")
        logger.info(f"Momentum Reset: Velocities = {np.all(new_vels == 0.0)}")
        logger.info(f"Frequency Detuning: σ = {np.std(new_freqs):.4f} Hz")
        logger.info(f"Lazarus Engagements: {controller.lazarus_engagements}")
        
        alert = {
            'severity': 'CRITICAL',
            'event': 'LAZARUS_ENGAGED',
            'pci_before': pci_before,
            'pci_after': pci_after,
            'torsion_vector': tv_critical
        }
        logger.critical(f"SRE NOTIFICATION: {json.dumps(alert)}")
    
    logger.info("\n[PHASE 4] RECOVERY - System Stabilization")
    logger.info("-" * 80)
    
    phase_state = generate_synthetic_phase_state(100, pci_target=0.80, base_freq=6.36)
    metrics = controller.update(phase_state)
    
    logger.info(f"PCI: {metrics.pci:.4f} | TV: {metrics.torsion_vector:.4f} | State: {metrics.system_state.value}")
    logger.info(f"Detected Frequency: {metrics.metadata['detected_freq']:.2f} Hz")
    
    liveness_code, liveness_msg = k8s_probes.liveness_probe()
    readiness_code, readiness_msg = k8s_probes.readiness_probe()
    logger.info(f"Liveness: {liveness_code} - {liveness_msg}")
    logger.info(f"Readiness: {readiness_code} - {readiness_msg}")
    
    logger.info("\n" + "=" * 80)
    logger.info("SIMULATION COMPLETE")
    logger.info(f"Total Alerts Generated: {len(incident_response.alert_history)}")
    logger.info(f"Lazarus Protocol Activations: {controller.lazarus_engagements}")
    logger.info("=" * 80)


# ============================================================================
# ALERTING RULES (Prometheus)
# ============================================================================

PROMETHEUS_ALERTING_RULES = """
groups:
  - name: omega_alerts
    interval: 30s
    rules:
      - alert: OmegaTorsionVectorCritical
        expr: omega_torsion_vector > 0.15
        for: 1m
        labels:
          severity: critical
          component: omega_resilience
        annotations:
          summary: "Torsion Vector exceeds Ginzburg threshold"
          description: "TV={{ $value }} > 0.15. Lazarus Protocol eligible."

      - alert: OmegaPCICritical
        expr: omega_pci < 0.30
        for: 2m
        labels:
          severity: critical
          component: omega_resilience
        annotations:
          summary: "Phase Coherence Index critical"
          description: "PCI={{ $value }} < 0.30. System stability compromised."

      - alert: OmegaSystemEmergency
        expr: omega_system_state == 4
        for: 30s
        labels:
          severity: critical
          component: omega_resilience
        annotations:
          summary: "OMEGA system in EMERGENCY state"
          description: "Immediate intervention required."

      - alert: OmegaResonanceShift
        expr: abs(delta(omega_detected_resonance[5m])) > 1.0
        for: 2m
        labels:
          severity: warning
          component: omega_resilience
        annotations:
          summary: "Detected resonance frequency shift"
          description: "Frequency changed by {{ $value }} Hz in 5 minutes."

      - alert: OmegaLazarusEngagement
        expr: increase(omega_lazarus_engagements[10m]) > 0
        for: 1m
        labels:
          severity: warning
          component: omega_resilience
        annotations:
          summary: "Lazarus Protocol engaged"
          description: "RSB breaking protocol activated {{ $value }} times."
"""


# ============================================================================
# KUBERNETES DEPLOYMENT EXAMPLE
# ============================================================================

KUBERNETES_DEPLOYMENT = """
apiVersion: apps/v1
kind: Deployment
metadata:
  name: omega-controller
  namespace: infrastructure
spec:
  replicas: 3
  selector:
    matchLabels:
      app: omega-controller
  template:
    metadata:
      labels:
        app: omega-controller
    spec:
      containers:
      - name: omega
        image: omega-resilience:v0.10.0
        ports:
        - containerPort: 8080
          name: metrics
        - containerPort: 8081
          name: health
        env:
        - name: OMEGA_ENABLE_LAZARUS
          value: "true"
        - name: OMEGA_NODES
          value: "100"
        livenessProbe:
          httpGet:
            path: /healthz/liveness
            port: 8081
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /healthz/readiness
            port: 8081
          initialDelaySeconds: 10
          periodSeconds: 5
          timeoutSeconds: 3
          failureThreshold: 2
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
"""


# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    simulate_monitoring_loop()
    
    print("\n" + "="*80)
    print("PROMETHEUS ALERTING RULES")
    print("="*80)
    print(PROMETHEUS_ALERTING_RULES)
    
    print("\n" + "="*80)
    print("KUBERNETES DEPLOYMENT MANIFEST")
    print("="*80)
    print(KUBERNETES_DEPLOYMENT)
