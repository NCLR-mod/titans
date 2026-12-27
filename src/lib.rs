//! 泰坦生存 (The Titans) for NCLR Horizon.
//!
//! 0.1.0: original The Titans entity models/textures, attributes, legacy boss
//! bars and procedural idle/walk/death posing.

use mod_api::*;
use std::sync::Mutex;

mod titan_data;

#[derive(Default)]
struct TitansMod;

struct ActiveBar {
    entity: u32,
    viewers: Vec<PlayerRef>,
}

static BARS: Mutex<Vec<Option<ActiveBar>>> = Mutex::new(Vec::new());

fn titan_index(kind: &str) -> Option<usize> {
    let name = kind.strip_prefix("titans:").unwrap_or(kind);
    titan_data::TITANS.iter().position(|t| t.name == name)
}

fn bar_id(info: &titan_data::TitanInfo) -> String {
    format!("titans:bar_{}", info.name)
}

fn bar_title(info: &titan_data::TitanInfo) -> Text {
    Text::literal(format!("titans:{}", info.name))
}

fn lock_bars() -> std::sync::MutexGuard<'static, Vec<Option<ActiveBar>>> {
    let mut guard = BARS.lock().unwrap_or_else(|e| e.into_inner());
    if guard.len() < titan_data::TITANS.len() {
        guard.resize_with(titan_data::TITANS.len(), || None);
    }
    guard
}

fn release_bar(host: &mut dyn ServerHost, idx: usize, entity: u32) {
    let taken = {
        let mut guard = lock_bars();
        match guard[idx].as_ref() {
            Some(active) if active.entity == entity => guard[idx].take(),
            _ => None,
        }
    };
    if taken.is_some() {
        let id = bar_id(&titan_data::TITANS[idx]);
        if let Some(bar) = host.boss_bar(&id) {
            let _ = bar.remove(host);
        }
    }
}

fn has_viewer(list: &[PlayerRef], uuid: u128) -> bool {
    list.iter().any(|p| p.uuid() == uuid)
}

// ---------------------------------------------------------------- client HUD

fn draw_titan_bar(
    batch: &mut dyn DrawContext,
    info: &titan_data::TitanInfo,
    screen_w: f32,
    top_y: f32,
    progress: f32,
    zh: bool,
) {
    let center = (screen_w * 0.5).round() as i32;
    let frame_x = center - 38;
    let frame_y = top_y.round() as i32 - 7;
    let bar_y = frame_y + 3;
    let p = if progress.is_finite() {
        progress.clamp(0.0, 1.0)
    } else {
        0.0
    };
    let fill_w = ((p * 256.0).round() as i32).clamp(0, 256);
    let Ok(frame_id) = Identifier::parse(&format!("titans:{}", info.bar_texture)) else {
        return;
    };
    let Ok(back_id) = Identifier::parse(&format!("titans:{}", info.bar2_texture)) else {
        return;
    };
    let mut draws = Vec::with_capacity(3);
    // Frame (256x36 at uv 0,0).
    draws.push(GuiDraw::Texture {
        id: frame_id.clone(),
        x: frame_x,
        y: frame_y,
        w: 256,
        h: 36,
        uv: [0.0, 0.0],
        src: [256, 36],
        tex: [256, 256],
        color: 0xFFFF_FFFF,
    });
    // Depleted background strip at v=46.
    draws.push(GuiDraw::Texture {
        id: back_id,
        x: frame_x,
        y: bar_y,
        w: 256,
        h: 60,
        uv: [0.0, 46.0 / 256.0],
        src: [256, 60],
        tex: [256, 256],
        color: 0xFFFF_FFFF,
    });
    // Current health fill strip (same sheet, v=46, width = progress * 256).
    if fill_w > 0 {
        draws.push(GuiDraw::Texture {
            id: frame_id,
            x: frame_x,
            y: bar_y,
            w: fill_w,
            h: 60,
            uv: [0.0, 46.0 / 256.0],
            src: [fill_w, 60],
            tex: [256, 256],
            color: 0xFFFF_FFFF,
        });
    }
    let _ = batch.gui_paint(&draws);

    let title = if zh { info.zh } else { info.en };
    let tw = batch.text_width(title);
    batch.text(
        title,
        [center as f32 - tw * 0.5, (frame_y + info.name_y) as f32],
        info.title_color,
        true,
    );
    let hp = ((p as f64) * info.max_health).round().max(0.0) as i64;
    let hp_text = hp.to_string();
    let hw = batch.text_width(&hp_text);
    batch.text(
        &hp_text,
        [
            center as f32 - hw * 0.5,
            (frame_y + info.health_y) as f32,
        ],
        0xFFFF_FFFF,
        true,
    );
}

// ------------------------------------------------------------- pose animation

fn is_leg(leaf: &str) -> bool {
    let lower = leaf.to_ascii_lowercase();
    lower.contains("leg") || lower.contains("thigh") || lower.contains("femur")
}

fn is_arm(leaf: &str) -> bool {
    let lower = leaf.to_ascii_lowercase();
    lower.contains("arm") || lower.contains("shoulder")
}

fn anim_part(pose: &mut PartPose, full: &str, leaf: &str, age: f32, walk: f32, speed: f32, death: f32) {
    let swing = (walk * 0.6662).sin() * speed * 0.6;
    let side = if leaf.contains("Left") || leaf.contains("left") || leaf.contains("_0") || leaf.contains("_2") {
        1.0
    } else {
        -1.0
    };
    if is_leg(leaf) {
        pose.x_rot += swing * side;
    } else if is_arm(leaf) {
        pose.x_rot -= swing * side * 0.8;
        pose.z_rot += (age * 0.04 + side).sin() * 0.05 * (0.35 + speed);
    }
    // Root/core sway (shifts and tips the whole model).
    let core = matches!(
        full,
        "Body" | "head_body" | "ZombieTitan" | "Titan" | "CreeperTitan" | "wither"
    );
    if core {
        pose.y += (age * 0.05).sin() * 0.12;
        pose.z_rot += (age * 0.035).sin() * 0.015;
        if death > 0.0 {
            let p = (death / 20.0).clamp(0.0, 1.0);
            pose.x_rot += p * 1.25;
            pose.z_rot += p * 0.18;
            pose.y -= p * 0.35;
        }
    }
}

#[mod_api::horizon_mod]
impl Hooks for TitansMod {
    fn register(&self, r: &mut dyn Registrar, _: &RegistrationContext) {
        for &(path, template, attributes) in titan_data::TITAN_ATTRIBUTES {
            let attrs = attributes
                .iter()
                .map(|&(name, value)| (name.to_owned(), value))
                .collect();
            let _ = r.declare_entity_attributes(path, template, attrs);
        }
    }

    fn entity_tick_listened(&self, _: &mut dyn ServerHost, event: &mut EntityTickListenedEvent) {
        event.listened = true;
    }

    fn entity_tick_post(&self, host: &mut dyn ServerHost, event: &mut EntityTickPostEvent<'_>) {
        let Some(idx) = titan_index(event.kind) else {
            return;
        };
        let Some(ent) = host.entity(event.entity) else {
            return;
        };
        let Some(living) = host.living(ent) else {
            return;
        };
        let Some(health) = living.health(host) else {
            return;
        };
        let Some(max_health) = living.max_health(host) else {
            return;
        };
        if max_health <= 0.0 {
            return;
        }

        let (old_entity, old_viewers) = {
            let guard = lock_bars();
            match guard[idx].as_ref() {
                Some(active) => (Some(active.entity), active.viewers.clone()),
                None => (None, Vec::new()),
            }
        };
        // One live titan per type owns that type's bar.
        if let Some(other) = old_entity {
            if other != event.entity {
                let other_alive = host
                    .entity(other)
                    .and_then(|e| host.living(e))
                    .and_then(|l| l.health(host))
                    .is_some_and(|h| h > 0.0);
                if other_alive {
                    return;
                }
            }
        }

        let trackers = ent.trackers(host).unwrap_or_default();
        let info = &titan_data::TITANS[idx];
        let id = bar_id(info);
        let mut created = false;
        let mut bar = host.boss_bar(&id);
        if bar.is_none() {
            if let Ok(Some(b)) = host.create_boss_bar(&id, bar_title(info)) {
                bar = Some(b);
                created = true;
            }
        }
        let Some(bar) = bar else {
            return;
        };
        if created {
            let _ = bar.set_color(host, BossBarColor::Purple);
            let _ = bar.set_overlay(host, BossBarOverlay::Progress);
            let _ = bar.set_darken_screen(host, true);
        }
        let max_i = (max_health.round() as i32).max(1);
        let val_i = (health.ceil() as i32).clamp(0, max_i);
        let _ = bar.set_max(host, max_i);
        let _ = bar.set_value(host, val_i);

        let same_owner = old_entity == Some(event.entity);
        if !same_owner {
            for p in &old_viewers {
                let _ = bar.remove_player(host, *p);
            }
        } else {
            for p in &old_viewers {
                if !has_viewer(&trackers, p.uuid()) {
                    let _ = bar.remove_player(host, *p);
                }
            }
        }
        for p in &trackers {
            if !same_owner || !has_viewer(&old_viewers, p.uuid()) {
                let _ = bar.add_player(host, *p);
            }
        }
        let mut guard = lock_bars();
        guard[idx] = Some(ActiveBar {
            entity: event.entity,
            viewers: trackers,
        });
    }

    fn living_death(&self, host: &mut dyn ServerHost, event: &mut LivingDeathEvent<'_>) -> Flow {
        if let Some(idx) = titan_index(event.kind) {
            release_bar(host, idx, event.entity);
        }
        Flow::Continue
    }

    fn entity_leave_level(&self, host: &mut dyn ServerHost, event: &mut EntityLeaveLevelEvent<'_>) {
        if let Some(idx) = titan_index(event.kind) {
            release_bar(host, idx, event.entity);
        }
    }

    fn customize_boss_event_progress(
        &self,
        _: &dyn ClientHost,
        event: &mut CustomizeBossEventProgressEvent<'_>,
    ) -> Flow {
        let title = event.bar.name.plain();
        if let Some(name) = title.strip_prefix("titans:") {
            if titan_data::TITANS.iter().any(|t| t.name == name) {
                event.increment = 39;
                event.cancelled = true;
            }
        }
        Flow::Continue
    }

    fn gui_render_post(&self, host: &dyn ClientHost, event: &mut GuiRenderPostEvent<'_>) {
        if event.gui_hidden {
            return;
        }
        let Some(bars) = host.client_session().client_boss_bars() else {
            return;
        };
        if bars.is_empty() {
            return;
        }
        let zh = host
            .client_session()
            .client_language()
            .is_some_and(|l| l.to_ascii_lowercase().starts_with("zh"));
        let screen_w = event.batch.size()[0];
        let mut y = 12.0f32;
        for entry in &bars {
            let title = entry.name.plain();
            if let Some(name) = title.strip_prefix("titans:") {
                if let Some(info) = titan_data::TITANS.iter().find(|t| t.name == name) {
                    draw_titan_bar(event.batch, info, screen_w, y, entry.progress, zh);
                    y += 39.0;
                    continue;
                }
            }
            y += 19.0;
        }
    }

    fn living_model_posed(&self, _: &dyn LoopContext, event: &mut LivingModelPosedEvent<'_>) {
        let Some(rest) = event.layer.strip_prefix("titans:") else {
            return;
        };
        let Some(name) = rest.strip_suffix("#main") else {
            return;
        };
        if !titan_data::TITANS.iter().any(|t| t.name == name) {
            return;
        }
        let Some(living) = event.entity.living.as_ref() else {
            return;
        };
        let age = event.entity.age;
        let walk = living.walk_animation_pos;
        let speed = living.walk_animation_speed.clamp(0.0, 1.5);
        let death = living.death_time.max(0.0);
        let count = event.model.len();
        for i in 0..count {
            let Some(full) = event.model.name(i).map(str::to_owned) else {
                continue;
            };
            let Some(mut pose) = event.model.pose(i) else {
                continue;
            };
            let leaf = full.rsplit('.').next().unwrap_or(&full).to_owned();
            anim_part(&mut pose, &full, &leaf, age, walk, speed, death);
            let _ = event.model.set_pose(i, pose);
        }
    }
}