# NOTES

## Stage 0: Python basics

### Imports
- Python looks for imports in the folders listed in `sys.path`. With `python -c`, `sys.path[0]` is the folder I'm standing in. With `python some/script.py`, it's the script's own folder.
- So `from simulation.world import World` only works when the repo root is on `sys.path`. Run things from the root as modules: `python -m simulation.sim_robot`.

### notes
what self is - i know this (too basic)
when __init__ runs - (initializtion of everthing in class)
what _ does (and doesn't) protect, plus the silent typo bug (just programers agreement to not to touch)

angle vs angle(), why true_pose is read-only
true_pose должны читать только рендерер и тесты как «истинные» координаты мира (ground truth). Если разрешить её менять через сеттер, код робота или других модулей сможет читерить — «телепортироваться» в обход физики и датчиков, ломая реализм и делая тесты бессмысленными, потому что реальный робот не знает своё точное положение напрямую.

An ABC is a contract: it can't be instantiated, and a subclass that misses an abstract method fails when it's created.

An ABC can also contain shared logic that calls abstract methods (Template Method).

