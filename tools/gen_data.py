#!/usr/bin/env python3
"""Generate Titans data content: entity types (1:1 original attributes), spawn
eggs, lang, egg icons and the Rust table. Original models/textures are produced
by tools/convert_original_assets.py and are NOT touched here."""
import json
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
NS = "titans"
HEALTH_CAP = 1024.0  # Horizon engine max_health hard cap

# name, template, zh, en, bbox_scale, orig_hp, dmg, armor, knock_res, color, name_y, health_y,
# bar_texture, bar2_texture, egg colors
TITANS = [
    ("zombie_titan", "minecraft:zombie", "僵尸泰坦", "Zombie Titan", 4.0, 900.0, 915.0, 24.0, 1.0,
     0xFF00AA00, 15, 6, "bossbars/zombie_titan/zombie_titan_bar.png",
     "bossbars/zombie_titan/zombie_titan_bar_1.png", ((76, 128, 60), (46, 80, 40), (150, 210, 82))),
    ("skeleton_titan", "minecraft:skeleton", "骷髅泰坦", "Skeleton Titan", 4.0, 900.0, 915.0, 24.0, 1.0,
     0xFFFFFFFF, 17, 7, "bossbars/skeleton_titan/skeleton_titan_bar.png",
     "bossbars/skeleton_titan/skeleton_titan_bar_1.png", ((206, 206, 194), (136, 136, 126), (92, 96, 104))),
    ("creeper_titan", "minecraft:creeper", "苦力怕泰坦", "Creeper Titan", 4.0, 900.0, 975.0, 24.0, 1.0,
     0xFF55FF55, 17, 7, "bossbars/creeper_titan/creeper_titan_bar.png",
     "bossbars/creeper_titan/creeper_titan_bar2.png", ((74, 160, 58), (40, 96, 36), (170, 236, 104))),
    ("spider_titan", "minecraft:spider", "蜘蛛泰坦", "Spider Titan", 3.5, 900.0, 750.0, 20.0, 1.0,
     0xFF555555, 20, 11, "bossbars/spider_titan/spider_titan_bar.png",
     "bossbars/spider_titan/spider_titan_bar_1.png", ((68, 48, 42), (36, 24, 22), (190, 36, 28))),
    ("iron_golem_titan", "minecraft:iron_golem", "铁傀儡泰坦", "Iron Golem Titan", 3.5, 500000.0, 28000.0, 24.0, 1.0,
     0xFFFFFFFF, 20, 9, "bossbars/iron_golem_titan/ultima_iron_golem_titan_bar.png",
     "bossbars/iron_golem_titan/ultima_iron_golem_titan_bar_1.png", ((198, 198, 188), (124, 136, 124), (236, 206, 120))),
    ("blaze_titan", "minecraft:blaze", "烈焰人泰坦", "Blaze Titan", 4.0, 900.0, 915.0, 40.0, 1.0,
     0xFFFF5555, 23, 13, "bossbars/blaze_titan/blaze_titan_bar.png",
     "bossbars/blaze_titan/blaze_titan_bar_1.png", ((238, 168, 38), (172, 82, 18), (255, 230, 92))),
    ("ghast_titan", "minecraft:ghast", "恶魂泰坦", "Ghast Titan", 3.0, 900.0, 1500.0, 40.0, 1.0,
     0xFFAA0000, 18, 9, "bossbars/ghast_titan/ghast_titan_bar.png",
     "bossbars/ghast_titan/ghast_titan_bar_1.png", ((236, 230, 230), (164, 152, 152), (160, 54, 68))),
    ("wither_skeleton_titan", "minecraft:wither_skeleton", "凋灵骷髅泰坦", "Wither Skeleton Titan", 4.0, 900.0, 7850.0, 24.0, 1.0,
     0xFF000000, 18, 8, "bossbars/skeleton_titan/wither_skeleton_titan/wither_skeleton_titan_bar.png",
     "bossbars/skeleton_titan/wither_skeleton_titan/wither_skeleton_titan_bar_1.png",
     ((50, 50, 54), (26, 26, 30), (96, 96, 108))),
    ("ender_colossus", "minecraft:enderman", "末影巨像", "Ender Colossus", 4.5, 300000.0, 6750.0, 40.0, 1.0,
     0xFFAA00AA, 20, 12, "bossbars/ender_colossus/ender_colossus_bar.png",
     "bossbars/ender_colossus/ender_colossus_bar_1.png", ((28, 24, 38), (14, 12, 22), (156, 54, 214))),
    ("witherzilla", "minecraft:wither", "凋灵斯拉", "Witherzilla", 4.0, 1000000.0, 10.0, 100.0, 0.3,
     0xFFFFFFFF, 26, 16, "bossbars/god/witherzilla_bar.png",
     "bossbars/god/witherzilla_bar_1.png", ((38, 36, 44), (18, 16, 24), (174, 44, 204))),
]

TEMPLATE_DIMS = {
    "minecraft:zombie": (0.6, 1.95),
    "minecraft:skeleton": (0.6, 1.99),
    "minecraft:creeper": (0.6, 1.7),
    "minecraft:spider": (1.4, 0.9),
    "minecraft:iron_golem": (1.4, 2.7),
    "minecraft:blaze": (0.6, 1.8),
    "minecraft:ghast": (4.0, 4.0),
    "minecraft:wither_skeleton": (0.7, 2.4),
    "minecraft:enderman": (0.6, 2.9),
    "minecraft:wither": (0.9, 3.5),
}

EGG_ICON = ROOT / "assets" / NS / "textures" / "item"


def egg_icon(colors):
    base, dark, accent = colors
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((3, 1, 12, 14), fill=base + (255,))
    d.rectangle((4, 2, 11, 12), fill=base + (255,))
    d.rectangle((4, 13, 11, 13), fill=base + (255,))
    for x, y in ((5, 5), (9, 4), (6, 10), (10, 9), (8, 7), (11, 12), (4, 8)):
        im.putpixel((x, y), accent + (255,))
    for x, y in ((6, 3), (7, 3), (5, 4)):
        im.putpixel((x, y), tuple(min(255, c + 55) for c in base) + (255,))
    im.putpixel((5, 12), dark + (255,))
    im.putpixel((10, 12), dark + (255,))
    return im


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def attributes_for(template, orig_hp, dmg, armor, knock_res):
    attrs = {
        "minecraft:max_health": min(orig_hp, HEALTH_CAP),
        "minecraft:follow_range": 512.0,
        "minecraft:step_height": 3.0,
        "minecraft:armor": armor,
        "minecraft:knockback_resistance": knock_res,
    }
    # minecraft:ghast's template whitelist has no attack_damage; declaring it
    # aborts asset reload.
    if template != "minecraft:ghast":
        attrs["minecraft:attack_damage"] = dmg
    return attrs


def gen_rust():
    lines = [
        "// Generated by tools/gen_data.py. Do not edit by hand.\n",
        "pub struct TitanInfo {\n",
        "    pub name: &'static str,\n",
        "    pub template: &'static str,\n",
        "    pub zh: &'static str,\n",
        "    pub en: &'static str,\n",
        "    pub max_health: f64,\n",
        "    pub original_health: f64,\n",
        "    pub bar_texture: &'static str,\n",
        "    pub bar2_texture: &'static str,\n",
        "    pub title_color: u32,\n",
        "    pub name_y: i32,\n",
        "    pub health_y: i32,\n",
        "}\n\n",
        "pub const TITANS: &[TitanInfo] = &[\n",
    ]
    for (name, template, zh, en, _scale, orig_hp, _dmg, _armor, _kr, color, name_y,
         health_y, bar_tex, bar2_tex, _colors) in TITANS:
        lines.append(
            f'    TitanInfo {{ name: "{name}", template: "{template}", zh: "{zh}", en: "{en}", '
            f'max_health: {min(orig_hp, HEALTH_CAP)}, original_health: {orig_hp}, '
            f'bar_texture: "textures/entity/{bar_tex}", bar2_texture: "textures/entity/{bar2_tex}", '
            f'title_color: 0x{color:08X}, name_y: {name_y}, health_y: {health_y} }},\n'
        )
    lines.append("];\n\n")
    lines.append(
        "pub const TITAN_ATTRIBUTES: &[(&str, &str, &[(&str, f64)])] = &[\n"
    )
    for (name, template, _zh, _en, _scale, orig_hp, dmg, armor, knock_res, *_rest) in TITANS:
        attrs = attributes_for(template, orig_hp, dmg, armor, knock_res)
        body = ", ".join(f'("{k}", {v})' for k, v in attrs.items())
        lines.append(f'    ("{name}", "{template}", &[{body}]),\n')
    lines.append("];\n")
    (ROOT / "src" / "titan_data.rs").write_text("".join(lines), encoding="utf-8")


def main():
    en, zh = {}, {}
    for (name, template, zh_name, en_name, scale, orig_hp, dmg, armor, knock_res,
         _color, _ny, _hy, _bar, _bar2, colors) in TITANS:
        tw, th = TEMPLATE_DIMS[template]
        width, height = round(tw * scale, 3), round(th * scale, 3)
        eye_height = round(0.85 * height, 3)
        entity = {
            "template": template,
            "attributes": attributes_for(template, orig_hp, dmg, armor, knock_res),
            "width": width,
            "height": height,
            "eye_height": eye_height,
            "model": f"{NS}:{name}#main",
            "texture": f"{NS}:entity/{name}",
            "fire_immune": True,
        }
        write_json(ROOT / "data" / NS / "horizon" / "entity_type" / f"{name}.json", entity)

        egg = f"{name}_spawn_egg"
        write_json(ROOT / "data" / NS / "horizon" / "item" / f"{egg}.json", {
            "template": "minecraft:pig_spawn_egg",
            "components": {"minecraft:entity_data": {"id": f"{NS}:{name}"}},
        })
        write_json(ROOT / "assets" / NS / "items" / f"{egg}.json", {
            "model": {"type": "minecraft:model", "model": f"{NS}:item/{egg}"},
        })
        write_json(ROOT / "assets" / NS / "models" / "item" / f"{egg}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": f"{NS}:item/{egg}"},
        })
        icon = EGG_ICON / f"{egg}.png"
        icon.parent.mkdir(parents=True, exist_ok=True)
        egg_icon(colors).save(icon)

        en[f"entity.{NS}.{name}"] = en_name
        zh[f"entity.{NS}.{name}"] = zh_name
        en[f"item.{NS}.{egg}"] = f"{en_name} Spawn Egg"
        zh[f"item.{NS}.{egg}"] = f"{zh_name}刷怪蛋"

    write_json(ROOT / "assets" / NS / "lang" / "en_us.json", en)
    write_json(ROOT / "assets" / NS / "lang" / "zh_cn.json", zh)
    gen_rust()
    print(f"generated {len(TITANS)} titan entity types, spawn eggs and lang")


if __name__ == "__main__":
    main()