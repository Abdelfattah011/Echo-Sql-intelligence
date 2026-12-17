use clap::Parser;
use echo_rust_guard::RustQueryGuard;

#[derive(Parser, Debug)]
#[command(author, version, about, long_about = None)]
struct Args {
    #[arg(short, long)]
    sql: String,
}

fn main() {
    let args = Args::parse();
    let guard = RustQueryGuard::new();
    let result = guard.inspect(&args.sql);

    match serde_json::to_string(&result) {
        Ok(json) => println!("{}", json),
        Err(e) => eprintln!("{{\"error\": \"{}\"}}", e),
    }
}
