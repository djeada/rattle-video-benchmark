fn main() {
    let n = 800;
    let mut a = vec![vec![0.0f64; n]; n];
    let mut b = vec![vec![0.0f64; n]; n];
    for i in 0..n {
        for j in 0..n {
            a[i][j] = ((i * 31 + j * 17) % 100) as f64 / 10.0;
            b[i][j] = ((i * 13 + j * 7) % 100) as f64 / 10.0;
        }
    }
    let mut c = vec![vec![0.0f64; n]; n];
    for i in 0..n {
        for k in 0..n {
            let aik = a[i][k];
            for j in 0..n {
                c[i][j] += aik * b[k][j];
            }
        }
    }
    let mut trace = 0.0;
    for i in 0..n {
        trace += c[i][i];
    }
    println!("trace = {:.3}", trace);
}
