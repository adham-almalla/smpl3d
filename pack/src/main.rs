//! Wraps the built module as a component: pack MODULE OUT
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let module = std::fs::read(&a[1]).expect("module");
    let out = wit_component::ComponentEncoder::default().module(&module).and_then(|e| e.validate(true).encode()).expect("component");
    std::fs::write(&a[2], out).expect("write");
}
