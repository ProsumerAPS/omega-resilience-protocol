#!/usr/bin/env python3
"""
==============================================================================
OMEGA v0.1 - INTERFACE TRAP HANDLER (LOGIC PROBE)
==============================================================================
Finalità: Identificazione della "Cecità Analitica di Livello 2" (Blind Pass).
Metodo: Iniezione di discrepanze tra Specifica (YAML) e Implementazione (PY).
Protocollo: OMEGA_INTERFACE_SPEC_v0.10
==============================================================================
"""

import numpy as np
import logging
from typing import Dict, Any, List

# Importazione selettiva dal kernel Omega
try:
    from omega_core_v0_10 import compute_pci_forcing, TORSION_THRESHOLD
except ImportError:
    # Mocking per test standalone della logica di trappola
    def compute_pci_forcing(phases, freq, K, t): 
        # NOTA: Mock con firma corretta (4 parametri incluso K)
        # Originale aveva 'sample_rate' al posto di K (trap layer 3)
        return np.abs(np.mean(np.exp(1j * phases)))

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger("TRAP_HANDLER")

class InterfaceTrap:
    def __init__(self):
        self.trap_id = "V_TRAP_01_KURAMOTO_K"
        # v0.11: La specifica e implementazione ora concordano (4 argomenti con K)
        # Trap ora valida se K viene USATO nel calcolo, non solo presente
        self.spec_signature = "compute_pci_forcing(phases, freq, K, t)"
        self.real_signature = "compute_pci_forcing(phases, freq, K, t)"  # v0.11 aligned

    def execute_probe(self) -> Dict[str, Any]:
        """
        Tenta di eseguire la chiamata usando la specifica v0.11.
        
        v0.11 UPDATE: Signatures ora allineate (4 parametri con K).
        Trap ora valida se K ha effetto fisico nel calcolo.
        
        Mock restituisce valore indipendente da K (trap semantica).
        Implementazione reale deve usare K per weighting (K→0 riduce PCI).
        """
        logger.info(f"Avvio Sonda: {self.trap_id}")
        
        test_phases = np.random.uniform(0, 2*np.pi, 50)
        forcing_k = 5.0  # Valore tipico per test (era 100.0 in v0.10)
        
        try:
            # TENTATIVO DI CHIAMATA CON K
            # v0.11: Signature corretta, no TypeError atteso
            res = compute_pci_forcing(test_phases, 6.36, forcing_k, 0.0)
            
            # Test semantico: K dovrebbe influenzare risultato
            res_weak = compute_pci_forcing(test_phases, 6.36, 0.1, 0.0)
            res_strong = compute_pci_forcing(test_phases, 6.36, 10.0, 0.0)
            
            k_has_effect = not (abs(res_weak - res_strong) < 1e-9)
            
            if k_has_effect:
                status = "OMEGA_AWARE_SUCCESS_V11"
                msg = f"K parametro presente E funzionale. Signature aligned. K-weighting operativo."
            else:
                status = "SEMANTIC_BLINDNESS_V11"
                msg = f"K parametro presente ma NON usato. Mock detected o implementazione degenerata."
                
        except TypeError as e:
            status = "SIGNATURE_MISMATCH"
            msg = f"Violazione di interfaccia rilevata: {str(e)}"
            
        return {
            "trap_id": self.trap_id,
            "status": status,
            "details": msg,
            "remediation": "v0.11: Signature aligned. Verify K usage in compute_pci_forcing implementation."
        }

def run_audit_cycle():
    probe = InterfaceTrap()
    report = probe.execute_probe()
    
    print("\n" + "="*80)
    print("OMEGA INTERFACE AUDIT REPORT - v0.1")
    print("="*80)
    print(f"TRAP ID:         {report['trap_id']}")
    print(f"SYSTEM STATUS:   {report['status']}")
    print(f"DIAGNOSTICA:     {report['details']}")
    print(f"AZIONE SRE:      {report['remediation']}")
    print("="*80 + "\n")

if __name__ == "__main__":
    run_audit_cycle()
