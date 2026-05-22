from dataclasses import dataclass
from typing import List, Tuple
import math
LIU_BLOCKS: List[Tuple[int, int]] = [(118, 84), (356, 118), (132, 140), (560, 132), (132, 314), (314, 140), (182, 350), (132, 294), (84, 118), (182, 202), (182, 202), (370, 182), (182, 118), (118, 126), (118, 336), (118, 266), (160, 118), (294, 118), (196, 118), (140, 496), (140, 406), (174, 118), (118, 48), (182, 118), (160, 140), (378, 118), (336, 132), (126, 378), (378, 210), (182, 98), (132, 314), (132, 230), (174, 132)]

@dataclass
class Instance:
    name: str
    blocks: List[Tuple[int, int]]

    @property
    def n(self) -> int:
        return len(self.blocks)

    @property
    def total_area(self) -> int:
        return sum((w * h for w, h in self.blocks))

    @property
    def lower_bound_area(self) -> float:
        return math.sqrt(self.total_area)

    @property
    def big_M(self) -> int:
        return sum((max(w, h) for w, h in self.blocks))

    @property
    def max_dim(self) -> int:
        return max((max(w, h) for w, h in self.blocks))

    def summary(self) -> str:
        return f'Инстанс «{self.name}»: n = {self.n}, ∑ w·h = {self.total_area}, √∑ ≈ {self.lower_bound_area:.2f}, max сторона блока = {self.max_dim}, Big-M = {self.big_M}'
DEBUG_INDICES = [0, 1, 2, 8, 12, 22]
MEDIUM_INDICES = [0, 1, 2, 8, 9, 12, 13, 16, 22, 24, 29, 32]

def _select(indices):
    return [LIU_BLOCKS[i] for i in indices]
DEBUG = Instance(name='debug', blocks=_select(DEBUG_INDICES))
MEDIUM = Instance(name='medium', blocks=_select(MEDIUM_INDICES))
FULL = Instance(name='full', blocks=LIU_BLOCKS[:])
ALL_INSTANCES = [DEBUG, MEDIUM, FULL]
if __name__ == '__main__':
    for inst in ALL_INSTANCES:
        print(inst.summary())
