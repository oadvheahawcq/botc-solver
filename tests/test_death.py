"""D1 生死模型测试：账本 + 小恶魔 + 处决 + 士兵/僧侣/镇长 + 胜负。"""
from __future__ import annotations

import unittest

from botc_solver import (
    DEMON,
    EVIL,
    GOOD,
    MINION,
    OUTSIDER,
    TOWNSFOLK,
    DeathLedger,
    Facts,
    Role,
    Script,
    World,
    check_world,
    empath_claim,
    role_claim,
    role_assignments,
    solve,
)


def make_script(counts):
    roles = (
        Role("共情者", TOWNSFOLK),
        Role("洗衣妇", TOWNSFOLK),
        Role("数学家", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("士兵", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("陌客", OUTSIDER),
        Role("投毒者", MINION),
        Role("男爵", MINION),
        Role("小恶魔", DEMON),
    )
    return Script(roles, counts)


def make_facts(players, claims, ledger=None):
    return Facts(
        players=tuple(players),
        seating=tuple(players),
        claims=tuple(claims),
        ledger=ledger,
    )


def w(script, **role_of):
    return World(dict(role_of), script)


def claims_for(world, players, extra=()):
    """按世界的真实角色生成角色声明（邪恶玩家的声明本来也自由）。"""
    return [role_claim(p, world.role_of[p]) for p in players] + list(extra)


class TestD1Death(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.roles = [
            role_claim("p1", "共情者"),
            role_claim("p2", "洗衣妇"),
            role_claim("p3", "厨师"),
            role_claim("p4", "小恶魔"),
            role_claim("p5", "男爵"),
        ]
        self.world = w(
            self.script,
            p1="共情者", p2="洗衣妇", p3="厨师", p4="小恶魔", p5="男爵",
        )

    def check(self, ledger=None, world=None, claims=None):
        return check_world(
            world or self.world,
            make_facts(self.players, claims or self.roles, ledger),
        )

    # ---- 夜晚死亡 ----

    def test_night_death_ok(self):
        ledger = DeathLedger(night_deaths={1: ("p3",)})
        self.assertIsNotNone(self.check(ledger))

    def test_soldier_cannot_die_to_demon(self):
        world = w(self.script, p1="共情者", p2="洗衣妇", p3="士兵", p4="小恶魔", p5="男爵")
        ledger = DeathLedger(night_deaths={1: ("p3",)})
        self.assertIsNone(self.check(ledger, world=world, claims=claims_for(world, self.players)))

    def test_poisoned_soldier_can_die(self):
        # 官方例子：投毒者先毒士兵，小恶魔再攻击 -> 士兵死亡
        world = w(self.script, p1="共情者", p2="洗衣妇", p3="士兵", p4="小恶魔", p5="投毒者")
        ledger = DeathLedger(night_deaths={1: ("p3",)})
        self.assertIsNotNone(self.check(ledger, world=world, claims=claims_for(world, self.players)))

    def test_mayor_can_die_if_storyteller_does_not_redirect(self):
        world = w(self.script, p1="共情者", p2="洗衣妇", p3="镇长", p4="小恶魔", p5="男爵")
        ledger = DeathLedger(night_deaths={1: ("p3",)})
        self.assertIsNotNone(self.check(ledger, world=world, claims=claims_for(world, self.players)))

    # ---- 0 死亡的夜晚 ----

    def test_zero_death_requires_explanation(self):
        ledger = DeathLedger()  # N1 无人死亡
        self.assertIsNone(self.check(ledger))  # 无士兵/僧侣/镇长 -> 解释不了

    def test_zero_death_with_monk(self):
        world = w(self.script, p1="共情者", p2="洗衣妇", p3="僧侣", p4="小恶魔", p5="男爵")
        self.assertIsNotNone(
            self.check(DeathLedger(), world=world, claims=claims_for(world, self.players))
        )

    def test_zero_death_with_soldier(self):
        world = w(self.script, p1="共情者", p2="洗衣妇", p3="士兵", p4="小恶魔", p5="男爵")
        self.assertIsNotNone(
            self.check(DeathLedger(), world=world, claims=claims_for(world, self.players))
        )

    # ---- 处决 ----

    def test_execution_kills_soldier(self):
        world = w(self.script, p1="共情者", p2="洗衣妇", p3="士兵", p4="小恶魔", p5="男爵")
        ledger = DeathLedger(executions={1: ("p3", True)})
        self.assertIsNotNone(
            self.check(ledger, world=world, claims=claims_for(world, self.players))
        )

    def test_execution_of_demon_ends_game(self):
        # p3 是恶魔，p4 是男爵，p5 是僧侣；白天处决 p3 -> 善良胜
        world = w(self.script, p1="共情者", p2="洗衣妇", p3="小恶魔", p4="男爵", p5="僧侣")
        claims = claims_for(world, self.players)
        ledger = DeathLedger(executions={1: ("p3", True)})
        self.assertIsNotNone(self.check(ledger, world=world, claims=claims))

        # 账本若继续到第 2 夜，说明游戏没在该处结束 -> 拒绝
        ledger2 = DeathLedger(executions={1: ("p3", True)}, night_deaths={2: ("p1",)})
        self.assertIsNone(self.check(ledger2, world=world, claims=claims))

    # ---- 胜负 ----

    def test_evil_win_at_two_alive(self):
        # N1 p1、N2 p2、N3 p3 死亡 -> 只剩 p4/p5；账本继续到 D3 -> 应已结束
        ledger = DeathLedger(
            night_deaths={1: ("p1",), 2: ("p2",), 3: ("p3",)},
            executions={3: ("p4", True)},
        )
        self.assertIsNone(self.check(ledger))

    # ---- 声明与死亡 ----

    def test_claim_after_death_is_impossible(self):
        # p1 在 N1 死亡；第 2 天的共情者声明不可能
        ledger = DeathLedger(night_deaths={1: ("p1",), 2: ("p2",)})
        claims = self.roles + [empath_claim("p1", 1, day=2)]
        self.assertIsNone(self.check(ledger, claims=claims))

    def test_claim_on_death_night_is_allowed(self):
        # p1 在 N1 死亡，但 N1 当晚仍可行动并获取信息
        ledger = DeathLedger(night_deaths={1: ("p1",)})
        claims = self.roles + [empath_claim("p1", 1, day=1)]
        self.assertIsNotNone(self.check(ledger, claims=claims))

    def test_empath_neighbors_skip_dead(self):
        # p2 在 N1 死；N2 时 p1 的邻座应是 p3、p5，而不是 p2
        world = w(self.script, p1="共情者", p2="男爵", p3="厨师", p4="小恶魔", p5="洗衣妇")
        claims = claims_for(world, self.players) + [empath_claim("p1", 0, day=2)]
        ledger = DeathLedger(night_deaths={1: ("p2",), 2: ("p3",)})
        self.assertIsNotNone(self.check(ledger, world=world, claims=claims))

    # ---- 输出：只给初始角色 ----

    def test_role_assignments_only(self):
        claims = self.roles
        ledger = DeathLedger(night_deaths={1: ("p3",)})
        sols = solve(self.script, make_facts(self.players, claims, ledger))
        self.assertTrue(sols)
        roles = role_assignments(sols)
        self.assertTrue(all(isinstance(r, dict) for r in roles))
        self.assertTrue(all(set(r) == set(self.players) for r in roles))
        # p3 夜间死亡；D1 不建模自杀传位，所以 p3 不可能是小恶魔
        self.assertTrue(all(r["p3"] != "小恶魔" for r in roles))


if __name__ == "__main__":
    unittest.main()
