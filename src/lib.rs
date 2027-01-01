//! Smpl3D's tools for SolidCraft. make.py writes the manifest this reads its panel from.
wit_bindgen::generate!({ path: "wit", world: "panel-plugin" });

use craft::plugin::types::{FieldFailure, PluginError};
use craft::plugin::ui::{ButtonSpec, Declarations, DesignKind, DockZone, Layout, Node, PanelSpec, RibbonGroup, RibbonTab, UiEvent, Widget, WorkspaceSpec};
use craft::plugin::{commands, forms, ui};
use serde_json::{Map, Value, json};

struct Plugin;
type Out<T> = Result<T, PluginError>;

fn invalid(field: &str, reason: impl ToString) -> PluginError {
    PluginError::InvalidInput(FieldFailure { field: field.into(), reason: reason.to_string() })
}
fn run(command: &str, args: Value) -> Out<Value> {
    serde_json::from_str(&commands::run(command, &args.to_string())?).map_err(|e| invalid(command, e))
}
fn num(p: &Value, key: &str) -> Out<f64> {
    p[key].as_f64().ok_or_else(|| invalid(key, "give a number"))
}
fn text<'a>(p: &'a Value, key: &str, default: &'a str) -> &'a str {
    p[key].as_str().unwrap_or(default)
}
fn flag(p: &Value, key: &str) -> bool {
    p[key].as_bool().unwrap_or(false)
}
fn picks<'a>(p: &'a Value, key: &str) -> &'a [Value] {
    p[key].as_array().map_or(&[], Vec::as_slice)
}
/// What was picked for a field that needs something.
fn needed<'a>(p: &'a Value, key: &str) -> Out<&'a [Value]> {
    let found = picks(p, key);
    if found.is_empty() { Err(invalid(key, "pick something first")) } else { Ok(found) }
}
fn names(p: &Value, key: &str) -> Out<Vec<Value>> {
    Ok(needed(p, key)?.iter().map(|s| s["name"].clone()).collect())
}
fn unit(axis: &str) -> [f64; 3] {
    match axis {
        "X" => [1.0, 0.0, 0.0],
        "Y" => [0.0, 1.0, 0.0],
        _ => [0.0, 0.0, 1.0],
    }
}
/// The point picked for "Place At", else the origin.
fn place(p: &Value) -> [f64; 3] {
    let at = picks(p, "at").first().map(|s| &s["point"]);
    [0, 1, 2].map(|i| at.and_then(|a| a[i].as_f64()).unwrap_or(0.0))
}
/// The middle of the box round these bodies.
fn middle(bodies: &[Value]) -> Out<[f64; 3]> {
    let found = run("document.inspect", json!({"measure": true, "timeline": false}))?;
    let (mut lo, mut hi) = ([f64::INFINITY; 3], [f64::NEG_INFINITY; 3]);
    for body in found["bodies"].as_array().into_iter().flatten().filter(|b| bodies.contains(&b["name"])) {
        for i in 0..3 {
            if let (Some(a), Some(b)) = (body["bbox"]["min"][i].as_f64(), body["bbox"]["max"][i].as_f64()) {
                lo[i] = lo[i].min(a);
                hi[i] = hi[i].max(b);
            }
        }
    }
    let mid = [0, 1, 2].map(|i| (lo[i] + hi[i]) / 2.0);
    Ok(if mid.iter().all(|m| m.is_finite()) { mid } else { [0.0; 3] })
}
/// The picked faces, body by body: a command works on one body's faces.
fn faces(p: &Value) -> Out<Vec<(Value, Vec<Value>)>> {
    let mut all: Vec<(Value, Vec<Value>)> = Vec::new();
    for face in needed(p, "faces")? {
        match all.iter_mut().find(|(body, _)| *body == face["body"]) {
            Some((_, points)) => points.push(face["point"].clone()),
            None => all.push((face["body"].clone(), vec![face["point"].clone()])),
        }
    }
    Ok(all)
}
/// The picked edges, each by its body and number.
fn edges(p: &Value) -> Out<Vec<Value>> {
    Ok(needed(p, "edges")?.iter().map(|e| json!({"body": e["body"], "index": e["index"]})).collect())
}
/// A new sketch on the chosen plane with one shape in it.
fn sketch(p: &Value, shape: &str, args: Value) -> Out<()> {
    let mut plane = json!({"plane": text(p, "plane", "XY")});
    let offset = p["offset"].as_f64().unwrap_or(0.0);
    if offset != 0.0 {
        plane["offset"] = json!(offset);
    }
    run("sketch.create", plane)?;
    run(shape, args)?;
    run("sketch.finish", json!({}))?;
    Ok(())
}
/// The sketch areas picked, sketch by sketch, then each face.
fn areas(p: &Value) -> Out<Vec<Map<String, Value>>> {
    let (mut sketches, mut flat): (Vec<(Value, Vec<Value>)>, Vec<Value>) = (Vec::new(), Vec::new());
    for area in needed(p, "profiles")? {
        if area["type"] == "face" {
            flat.push(json!({"face": area["point"], "face_body": area["body"]}));
        } else if let Some((_, list)) = sketches.iter_mut().find(|(sketch, _)| *sketch == area["sketch"]) {
            list.push(area["index"].clone());
        } else {
            sketches.push((area["sketch"].clone(), vec![area["index"].clone()]));
        }
    }
    let drawn = sketches.into_iter().map(|(sketch, list)| json!({"sketch": sketch, "profiles": list}));
    Ok(drawn.chain(flat).filter_map(|v| v.as_object().cloned()).collect())
}
fn combine(p: &Value, operation: &str) -> Out<()> {
    let target = names(p, "target")?.remove(0);
    let tools = names(p, "tools")?;
    if tools.contains(&target) {
        return Err(invalid("tools", "pick other bodies than the first one"));
    }
    run("solid.combine", json!({"target": target, "tools": tools, "operation": operation, "keep_tools": flag(p, "keep")}))?;
    Ok(())
}

fn tool(name: &str, p: &Value) -> Out<()> {
    match name {
        "rectangle" => sketch(p, "sketch.rectangle.center", json!({"center": [0, 0], "corner": [num(p, "width")? / 2.0, num(p, "height")? / 2.0]}))?,
        "circle" => sketch(p, "sketch.circle.center", json!({"center": [0, 0], "diameter": num(p, "diameter")?}))?,
        "polygon" => sketch(p, "sketch.polygon.inscribed", json!({"center": [0, 0], "radius": num(p, "diameter")? / 2.0, "sides": p["sides"]}))?,
        "extrude" => {
            for mut args in areas(p)? {
                args.insert("distance".into(), json!(num(p, "distance")?));
                args.insert("operation".into(), json!(text(p, "result", "auto")));
                if flag(p, "symmetric") {
                    args.insert("direction".into(), json!("symmetric"));
                }
                run("solid.extrude", Value::Object(args))?;
            }
        }
        "revolve" => {
            let line = &needed(p, "axis")?[0];
            let axis = if line["type"] == "edge" { json!({"edge": line["point"]}) } else { json!({"sketch": line["sketch"], "curve": line["id"]}) };
            for mut args in areas(p)? {
                args.insert("axis".into(), axis.clone());
                args.insert("angle".into(), json!(format!("{} deg", num(p, "angle")?)));
                args.insert("operation".into(), json!(text(p, "result", "new")));
                run("solid.revolve", Value::Object(args))?;
            }
        }
        "fillet" => drop(run("solid.fillet", json!({"edges": edges(p)?, "radius": num(p, "radius")?}))?),
        "chamfer" => drop(run("solid.chamfer", json!({"edges": edges(p)?, "distance": num(p, "distance")?}))?),
        "shell" => {
            for (body, points) in faces(p)? {
                run("solid.shell", json!({"faces": points, "body": body, "thickness": num(p, "thickness")?}))?;
            }
        }
        "offset" => {
            for (body, points) in faces(p)? {
                run("solid.offset_face", json!({"faces": points, "body": body, "distance": num(p, "distance")?}))?;
            }
        }
        "hole" => {
            for at in needed(p, "at")? {
                let mut args = json!({"position": at["point"], "diameter": num(p, "diameter")?});
                if !p["through"].as_bool().unwrap_or(true) {
                    args["depth"] = json!(num(p, "depth")?);
                }
                run("solid.hole", args)?;
            }
        }
        "move" => {
            let bodies = names(p, "bodies")?;
            let by = [num(p, "x")?, num(p, "y")?, num(p, "z")?];
            let angle = num(p, "angle")?;
            if angle == 0.0 && by == [0.0; 3] {
                return Err(invalid("x", "give a distance or an angle"));
            }
            let mut args = json!({"bodies": bodies, "translate": by, "copy": flag(p, "copy")});
            if angle != 0.0 {
                args["angle"] = json!(format!("{angle} deg"));
                args["axis"] = json!(unit(text(p, "axis", "Z")));
                args["origin"] = json!(middle(&bodies)?);
            }
            run("solid.move", args)?;
        }
        "scale" => {
            let bodies = names(p, "bodies")?;
            let origin = middle(&bodies)?;
            run("solid.scale", json!({"bodies": bodies, "factor": num(p, "factor")?, "origin": origin}))?;
        }
        "mirror" => {
            let plane = match picks(p, "face").first() {
                Some(face) => json!({"face": face["point"], "body": face["body"], "index": face["index"]}),
                None => json!(text(p, "plane", "YZ")),
            };
            run("solid.mirror", json!({"bodies": names(p, "bodies")?, "plane": plane, "combine": flag(p, "join")}))?;
        }
        "pattern" => {
            let axis = unit(text(p, "axis", "X"));
            run("solid.pattern.rectangular", json!({"bodies": names(p, "bodies")?, "dir1": axis, "count1": p["count"], "spacing1": num(p, "spacing")?}))?;
        }
        "circular" => {
            let angle = format!("{} deg", num(p, "angle")?);
            run("solid.pattern.circular", json!({"bodies": names(p, "bodies")?, "axis": text(p, "axis", "Z"), "count": p["count"], "angle": angle}))?;
        }
        "union" => combine(p, "join")?,
        "subtract" => combine(p, "cut")?,
        "intersect" => combine(p, "intersect")?,
        "box" => {
            let (l, w, [x, y, z]) = (num(p, "length")?, num(p, "width")?, place(p));
            let corner = [x - l / 2.0, y - w / 2.0, z];
            run("solid.box", json!({"length": l, "width": w, "height": num(p, "height")?, "corner": corner, "operation": text(p, "result", "new")}))?;
        }
        "cylinder" => drop(run(
            "solid.cylinder",
            json!({"diameter": num(p, "diameter")?, "height": num(p, "height")?, "base": place(p), "operation": text(p, "result", "new")}),
        )?),
        "sphere" => drop(run("solid.sphere", json!({"diameter": num(p, "diameter")?, "center": place(p), "operation": text(p, "result", "new")}))?),
        "look" => drop(run("appearance.assign", json!({"bodies": names(p, "bodies")?, "color": text(p, "colour", "#c9ccd1")}))?),
        _ => return Err(invalid("entry", format!("no tool `{name}`"))),
    }
    Ok(())
}

impl exports::craft::plugin::entry::Guest for Plugin {
    fn execute(entry: String, params: String) -> Out<String> {
        let params: Value = serde_json::from_str(&params).map_err(|e| invalid("params", e))?;
        if entry == "panel" {
            ui::show_panel("tools", true)?;
            return Ok("{}".into());
        }
        // A press in our panel: open the tool's form.
        if params["event"] == "press" && params["panel"].is_string() { forms::open(&entry, "{}")? } else { tool(&entry, &params)? }
        Ok("{}".into())
    }
}

/// The panel and workspace in the manifest, which the host wants to hear from us too.
fn declared() -> Option<Declarations> {
    let manifest: Value = serde_json::from_str(include_str!("../package/plugin.json")).ok()?;
    let ui = &manifest["runtime"]["ui"];
    let s = |v: &Value| v.as_str().unwrap_or_default().to_owned();
    let list = |v: &Value| v.as_array().cloned().unwrap_or_default();
    let zone = |v: &Value| match v.as_str() {
        Some("left") => DockZone::Left,
        Some("bottom") => DockZone::Bottom,
        _ => DockZone::Right,
    };
    let widget = |w: &Value| {
        if let Some(children) = w.get("group") {
            Widget::Group(list(children).iter().filter_map(|c| c.as_u64().map(|c| c as u32)).collect())
        } else if let Some(buttons) = w.get("toolbar") {
            Widget::Toolbar(list(buttons).iter().map(|b| ButtonSpec { label: s(&b["label"]), icon: b["icon"].as_str().map(Into::into), entry: s(&b["entry"]) }).collect())
        } else {
            Widget::Text(s(&w["text"]))
        }
    };
    let panels = list(&ui["panels"])
        .iter()
        .map(|p| PanelSpec {
            id: s(&p["id"]),
            title: s(&p["title"]),
            zones: list(&p["zones"]).iter().map(zone).collect(),
            layout: Layout { root: 0, nodes: list(&p["layout"]["nodes"]).iter().map(|n| Node { widget: widget(&n["widget"]) }).collect() },
        })
        .collect();
    let workspaces = list(&ui["workspaces"])
        .iter()
        .map(|w| WorkspaceSpec {
            id: s(&w["id"]),
            name: s(&w["name"]),
            icon: s(&w["icon"]),
            applies_to: list(&w["applies_to"])
                .iter()
                .map(|k| match k.as_str() {
                    Some("assembly") => DesignKind::Assembly,
                    Some("sketch") => DesignKind::Sketch,
                    _ => DesignKind::Part,
                })
                .collect(),
            ribbon: list(&w["ribbon"])
                .iter()
                .map(|t| RibbonTab {
                    name: s(&t["name"]),
                    groups: list(&t["groups"]).iter().map(|g| RibbonGroup { name: s(&g["name"]), entries: list(&g["entries"]).iter().map(s).collect() }).collect(),
                })
                .collect(),
            panels: list(&w["panels"]).iter().map(|p| (zone(&p[0]), list(&p[1]).iter().map(s).collect())).collect(),
            builtin_panels: list(&w["builtin_panels"]).iter().map(s).collect(),
            on_enter: None,
            on_exit: None,
        })
        .collect();
    Some(Declarations { ui_version: 1, panels, workspaces })
}

impl exports::craft::plugin::ui_provider::Guest for Plugin {
    fn describe() -> Declarations {
        declared().unwrap_or(Declarations { ui_version: 1, panels: vec![], workspaces: vec![] })
    }
    fn on_event(_: UiEvent) -> Out<()> {
        Ok(())
    }
    fn on_enter(_: String) -> Out<()> {
        Ok(())
    }
    fn on_exit(_: String) -> Out<()> {
        Ok(())
    }
}

export!(Plugin);
