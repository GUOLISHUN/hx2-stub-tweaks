"""Persistent guardian levels; native EudemonInfo supplies costs and defense.

Star equipment and its special effect context remain a separate integration.
Local progression rule: one rapport point for each credited monster defeat.
"""
from dataclasses import replace

F = None
LEVELS = {}
CACHE = {}


def startup(f, root):
    global F, LEVELS, CACHE
    F = f
    LEVELS = {int(r[0]): {'defense': int(r[1]), 'rapport': int(r[2]),
                         'material': int(r[3]), 'quantity': int(r[4])}
              for r in f.read_cse(root / 'data/Scp/EudemonInfo.cse')
              if len(r) >= 5 and r[0].isdigit()}
    with f.S.state_store.connect() as db:
        with db.cursor() as c:
            c.execute('CREATE TABLE IF NOT EXISTS hx2_local_guardian '
                      '(character_id INT PRIMARY KEY,level INT NOT NULL,rapport BIGINT NOT NULL) ENGINE=InnoDB')
            c.execute('SELECT character_id,level,rapport FROM hx2_local_guardian')
            CACHE = {cid: (level, rapport) for cid, level, rapport in c.fetchall()}
        db.commit()


def state():
    return CACHE.get(F.S.character_state.character_id, (0, 0)) if F else (0, 0)


def defense():
    # 守护神功能已整体关闭：不再提供等级对应的基础防御加成。
    return 0


def panel(base):
    amount = defense()
    fields = ('pdef_min', 'pdef_max', 'fire_def_min', 'fire_def_max',
              'ice_def_min', 'ice_def_max', 'elec_def_min', 'elec_def_max',
              'dark_def_min', 'dark_def_max')
    return replace(base, **{k: getattr(base, k) + amount for k in fields})


def push():
    # 守护神功能已整体关闭：不下发等级/默契属性帧，避免客户端据此渲染身旁守护神模型。
    return


def refresh_defenses():
    panel = F.S.current_hero_panel_stats()
    for frame in F.S.build_equipment_combat_property_bodies():
        F.send(frame, 'guardian effective defenses')
    for prop, field in enumerate(('fire_def_min', 'fire_def_max', 'ice_def_min', 'ice_def_max',
                                 'elec_def_min', 'elec_def_max', 'dark_def_min', 'dark_def_max'), 27):
        F.send(F.S.build_hero_single_property_body(prop, getattr(panel, field)), 'guardian elemental defenses')


def enable():
    # 守护神功能已整体关闭：不再自动开启、不再写入守护神存档。
    return


def world_ready():
    # 守护神功能已整体关闭：开局不自动开启、不推送等级帧。
    return


def on_kill(spawn):
    # 守护神功能已整体关闭：击杀不再累计默契、不再推送默契帧。
    return


def upgrade():
    # 守护神功能已整体关闭：禁止升级，不消耗材料。
    raise ValueError('守护神功能已关闭')


def menu():
    F.dialog('守护神修炼', '守护神功能已关闭，不显示身旁守护神模型，也不提供防御加成。', ())


def handle(name, args):
    if name == 'LocalGuardian_Menu':
        menu()
    elif name == 'LocalGuardian_Upgrade':
        upgrade()
    else:
        return False
    return True
