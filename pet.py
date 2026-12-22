"""入口：python3 pet.py --demo  ·  python3 pet.py --ai"""
import sys
import time
from brain import connect, offline, online
from world import World

HELP = """  /ai 接入 DeepSeek    /local 离线    /role 侦察员 或 /role 陪伴者
  /move 7 4 移动主人   /low 低电量实验    /reset 重置    /photo 最近快照
  /map 地图    /help 帮助    /exit 退出    坐标从左上角 (0,0) 开始"""
ROLES = {"侦察员": "冷静、简短，汇报坐标和电量", "陪伴者": "温柔、好奇，偶尔调皮"}
COLOR = sys.stdout.isatty()


def ink(s, color=96):
    return f"\033[{color}m{s}\033[0m" if COLOR else s


def main():
    world = World()
    client, history, role = None, [], "陪伴者"
    demo = "--demo" in sys.argv

    def status():
        state = "悬停" if world.airborne else "着陆"
        mode = "DeepSeek" if client else "离线规则"
        print(ink(f"  浮游 · {role}  /  {mode}  /  {state} {world.pos}  /  电量 {world.battery}%  /  快照 {len(world.frames)}", 93))

    def board(route=()):
        print("  " + world.board(route).replace("\n", "\n  "))
        print("  F 浮游   O 主人   # 墙   H 充电座   * 刚飞过的路径")

    def execute(name):
        result, route = world.run(name)
        print(ink(f"  ↳ {name}  ·  {result}", 92))
        if route or name == "observe":
            board(route)
        return dict(result=result, **world.state())

    def turn(text):
        if client:
            answer = online(client, text, ROLES[role], world, execute, history)
        else:
            answer = offline(text, world, execute)
            if role == "侦察员":
                answer = f"{answer}。坐标 {world.pos}，电量 {world.battery}%。"
            else:
                answer = "啾！" + answer
        print(ink("  浮游  ", 95) + answer)
        status()

    print(ink("\n  147  /  浮 游    <( •ᴗ• )>    WSL 飞行灵宠实验室  ·  二维模拟"))
    print("  角色标签  #陪伴者  #好奇  #会绕路    |    " + ROLES[role])
    if demo:
        print("  [离线演示] 规则选择动作，Python 执行。输入 /ai 启用大模型。")
        board()
        for line in ["跟我来，帮我拍张照", "返航"]:
            if COLOR:
                time.sleep(1.5)
            print(ink("\n  你    " + line))
            turn(line)
        world.battery = 100
        print("  [演示] 已在充电座补满电量。输入 /photo 查看刚才的快照。")
        print("\n  演示结束，轮到你了。试着说「过来」或输入 /ai。")
    print(HELP)
    status()
    auto = "--ai" in sys.argv
    while True:
        try:
            line = "/ai" if auto else input(ink("\n  你 › ")).strip()
            auto = False
            line.encode("utf-8")
            if not line:
                continue
            if line in ("/exit", "退出", "q"):
                break
            if line == "/ai":
                print("  在线模式会把后续对话和模拟状态发送给 DeepSeek，按用量计费。")
                client = connect()
                history.clear()
            elif line == "/local":
                client = None
                history.clear()
            elif line == "/reset":
                world = World()
                history.clear()
            elif line == "/map":
                board()
            elif line == "/photo":
                print(world.frames[-1] if world.frames else "  尚无模拟快照")
            elif line == "/low":
                world.battery = 12
                print("  测试电量已设为 12%，试试「跟我来」。")
            elif line.startswith("/role "):
                new = line[6:].strip()
                if new not in ROLES:
                    raise ValueError
                role = new
                print("  #" + role + " · " + ROLES[role])
                history.clear()
            elif line.startswith("/move "):
                _, x, y = line.split()
                world.move_owner(int(x), int(y))
                board()
            elif line.startswith("/"):
                print(HELP)
            else:
                turn(line)
                continue
            status()
        except (EOFError, KeyboardInterrupt):
            print("\n  再会！")
            break
        except (ValueError, UnicodeError):
            print("  请检查输入格式、字符或位置。输入 /help 查看示例。")
        except ImportError:
            print("  请先安装 openai，或使用项目虚拟环境。")
        except Exception as exc:
            print(f"  {type(exc).__name__} {getattr(exc, 'status_code', '')}，查看 /map 核对已执行动作。输入 /local 可离线继续。")


if __name__ == "__main__":
    main()
