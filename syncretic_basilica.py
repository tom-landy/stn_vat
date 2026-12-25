#!/usr/bin/env python3
"""
Basilica of the Iron Word (STLs 121-123): a three-storey church that lifts apart on magnets.

Sculpted in basilica_sculpt.py. Footprint, storey heights and magnet positions match the
first version. Give piece numbers to build only those, or --pack to repack what is in stl/.
"""
from frontline_street import BASILICA, run

if __name__ == "__main__":
    from basilica_sculpt import BASILICA as FLOORS
    run(FLOORS, (BASILICA,))
