"""
Simulation package for GridBot Phase 3.

Provides time-based robot animation, package pickup/delivery state machine,
and simulation overlay visualization.
"""

from simulation.movement import SPEED_SETTINGS, SimulationController, SimulationStateSnapshot
from simulation.visualization import SimulationVisualizer

__all__ = [
    "SPEED_SETTINGS",
    "SimulationController",
    "SimulationStateSnapshot",
    "SimulationVisualizer",
]
