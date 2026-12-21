fn depth(n: u64) -> u64 {
    let pad = [n; 64];
    if n == u64::MAX { return pad[3]; }
    depth(n + 1) + pad[(n % 64) as usize]
}
fn main() {
    println!("{}", depth(0));
}
