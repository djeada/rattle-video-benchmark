"""Generates a larger, ordinary Rust program (valid for rustc and for Rattle's Rust dialect).

  python3 tools/gen_big.py MODULES OUT.rs

Each module has a struct, a trait with an impl, generic code, closures, iterators, a Vec, a HashMap
and string formatting, and uses wrapping arithmetic so that neither toolchain panics on overflow.
main prints one checksum, so both builds can be checked against each other.
"""
import sys

n = int(sys.argv[1])
out = sys.argv[2]

parts = ["use std::collections::HashMap;\n"]
for k in range(n):
    parts.append(f"""
mod m{k} {{
    use std::collections::HashMap;

    #[derive(Debug, Clone)]
    pub struct Item {{
        pub id: u64,
        pub name: String,
        pub score: i64,
    }}

    pub trait Describe {{
        fn describe(&self) -> String;
        fn weight(&self) -> u64;
    }}

    impl Describe for Item {{
        fn describe(&self) -> String {{
            format!("{{}}:{{}}:{{}}", self.id, self.name, self.score)
        }}
        fn weight(&self) -> u64 {{
            (self.score.unsigned_abs()).wrapping_mul({k + 3}) ^ self.id
        }}
    }}

    pub fn largest<T: Describe>(items: &[T]) -> u64 {{
        items.iter().map(|i| i.weight()).max().unwrap_or(0)
    }}

    pub fn run(seed: u64) -> u64 {{
        let mut items: Vec<Item> = (0..{20 + k % 13})
            .map(|i| Item {{
                id: seed.wrapping_add(i as u64).wrapping_mul({2 * k + 7}),
                name: format!("item{{}}", i * {k + 1}),
                score: ((i as i64) * {k + 5}) % 97 - 40,
            }})
            .collect();
        items.sort_by_key(|i| i.score);
        let mut counts: HashMap<i64, u64> = HashMap::new();
        for it in &items {{
            *counts.entry(it.score % 7).or_insert(0) += 1;
        }}
        let mut keys: Vec<_> = counts.keys().copied().collect();
        keys.sort();
        let mut total = largest(&items);
        for key in keys {{
            total = total.wrapping_mul(31).wrapping_add(counts[&key] ^ (key as u64));
        }}
        for it in items.iter().filter(|i| i.score > {k % 11}) {{
            total = total.wrapping_add(it.describe().len() as u64);
        }}
        total
    }}
}}
""")

parts.append("\nfn main() {\n    let mut total: u64 = 0;\n")
for k in range(n):
    parts.append(f"    total = total.wrapping_mul(1099511628211).wrapping_add(m{k}::run({k} as u64 + 1));\n")
parts.append('    let mut seen: HashMap<u64, u64> = HashMap::new();\n    seen.insert(total % 1000, total);\n    println!("modules: {}", ' + str(n) + ');\n    println!("checksum: {}", total);\n}\n')

open(out, "w").write("".join(parts))
