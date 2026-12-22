"""灵宠的身体：离散的二维模拟，不能连接真实飞行器。"""
from collections import deque
from dataclasses import dataclass, field

HOME = (0, 2)
WALL = {(3, y) for y in range(1, 5)}
WIDTH, HEIGHT = 9, 5
COST, RESERVE = 3, 10


def path(start, target, blocked):
    """队列里先到的位置先搜索，第一次到达终点就是最少步数。"""
    queue = deque([(start, [])])
    seen = {start}
    while queue:
        (x, y), route = queue.popleft()
        if (x, y) == target:
            return route
        for point in [(x+1, y), (x, y-1), (x, y+1), (x-1, y)]:
            a, b = point
            if (0 <= a < WIDTH and 0 <= b < HEIGHT
                    and point not in seen and point not in blocked):
                queue.append((point, route + [point]))
                seen.add(point)
    return None


@dataclass
class World:
    pos: tuple = HOME
    owner: tuple = (7, 2)
    battery: int = 100
    airborne: bool = False
    frames: list = field(default_factory=list)

    def state(self):
        return dict(position=self.pos, owner=self.owner, battery=self.battery,
                    flying=self.airborne, dock=HOME, frames=len(self.frames))

    def board(self, route=()):
        marks = {HOME: "H", self.owner: "O", self.pos: "F"}
        return "\n".join(" ".join(marks.get((x, y),
            "#" if (x, y) in WALL else "*" if (x, y) in route else ".")
            for x in range(WIDTH)) for y in range(HEIGHT))

    def move_owner(self, x, y):
        if (not 0 <= x < WIDTH or not 0 <= y < HEIGHT
                or (x, y) in WALL | {self.pos, HOME}):
            raise ValueError("目标越界或被占用")
        self.owner = (x, y)

    def run(self, action):
        """每次只接受一个白名单工具，返回真实的模拟结果。"""
        blocked = WALL | {self.owner}
        home = path(self.pos, HOME, blocked)
        if action == "observe":
            return "已观察模拟空间", []
        if action == "land":
            self.airborne = False
            return "原地降落", []
        if action == "return_home":
            if home is None or len(home)*COST > self.battery:
                self.airborne = False
                return "无法返航，已原地降落", []
            self.pos = HOME
            self.battery -= len(home)*COST
            self.airborne = False
            return "已返回充电座并降落", home
        if action not in ("follow", "snapshot"):
            return "未知工具，未执行", []
        if action == "follow":
            # 停在主人相邻的一格，不飞到主人身上。
            route = path(self.pos, self.owner, WALL)
            if route is None:
                return "目标不可达，未移动", []
            route = route[:-1]
            end = route[-1] if route else self.pos
            back = path(end, HOME, blocked)
            cost = len(route)*COST
        else:
            if not self.airborne:
                return "尚未起飞，没有拍摄", []
            route, back, cost = [], home, 2
        if back is None or self.battery < cost + COST*len(back) + RESERVE:
            result, steps = self.run("return_home")
            return "电量或返航余量不足，取消原动作。" + result, steps
        self.battery -= cost
        if action == "follow":
            self.pos, self.airborne = end, True
            return f"绕开障碍，移动 {len(route)} 格，在主人旁悬停", route
        self.frames.append(self.board())
        return f"已记录模拟快照 #{len(self.frames)}（字符地图）", []
