# Slots-Survivors
A slots rogue-like gambling game!

Pull the lever, score points from your rolls, and hit the quota before you run out of pulls. Survive a round and you open a chest: a strip of upgrades spins past and stops on three of them, and you pick one (extra rolls, double-scoring 7s, wild symbols, insurance and more) to prepare for the next, harder quota. Miss it and the run is over.

There is no betting. It's just you, the machine, and a quota that keeps going up.

Video demo: https://youtu.be/_4LyhSBb59Y

## Tech Stack
- **Python 3**: game logic
- **pygame**: rendering and input

The game runs locally. It also serves as a showcase of core data structures (sets, lists, dictionaries) used in real gameplay systems.

## How to Run

You need **Python 3.10 – 3.13**. pygame does not support Python 3.14 yet, so `pip install` will fail on it.

```bash
git clone https://github.com/dustycode54/Slots-Survivors.git
cd Slots-Survivors
pip install -r requirements.txt

python main.py           # start the game
python -m pytest         # run the tests
```

Run both commands from the project root so the `src` package can be found.

## Docs
- [Interfaces](docs/interfaces.md): shared data shapes and function names
- [Project Overview](docs/project_overview.md)
- [pygame Study Guide](docs/pygame_info.md)
- [Implementation Plan](docs/implementation.md)
