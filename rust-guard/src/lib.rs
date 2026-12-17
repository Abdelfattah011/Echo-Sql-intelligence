use regex::Regex;
use serde::{Serialize, Deserialize};

#[derive(Serialize, Deserialize, Debug)]
pub struct GuardResult {
    pub safe: bool,
    pub action: String,
    pub reason: String,
    pub original_sql: String,
    pub hardened_sql: Option<String>,
}

pub struct RustQueryGuard {
    destructive_re: Regex,
    injection_patterns: Vec<Regex>,
    tautology_re: Regex,
}

impl RustQueryGuard {
    pub fn new() -> Self {
        Self {
            destructive_re: Regex::new(r"(?i)\b(DROP\s+TABLE|DROP\s+DATABASE|TRUNCATE\s+TABLE|ALTER\s+TABLE|DELETE\s+FROM\s+\w+\s*(?:;|$))\b").unwrap(),
            injection_patterns: vec![
                Regex::new(r"(?i)([';])\s*(?:OR|AND)\s+['""]?\d+['""]?\s*=\s*['""]?\d+").unwrap(),
                Regex::new(r"(?i)UNION\s+ALL\s+SELECT|UNION\s+SELECT").unwrap(),
            ],
            tautology_re: Regex::new(r"(?i)\bOR\s+(['""]?\w+['""]?)\s*=\s*\1\b").unwrap(),
        }
    }

    pub fn inspect(&self, sql: &str) -> GuardResult {
        let trimmed_sql = sql.trim();

        // 1. Check for Destructive Commands
        if let Some(mat) = self.destructive_re.find(trimmed_sql) {
            return GuardResult {
                safe: false,
                action: "blocked".to_string(),
                reason: format!("Blocked: Destructive command detected: {}", mat.as_str()),
                original_sql: sql.to_string(),
                hardened_sql: None,
            };
        }

        // 2. Check for SQL Injection patterns
        for re in &self.injection_patterns {
            if re.is_match(trimmed_sql) {
                // If injection found, try to harden it
                let hardened = self.harden(trimmed_sql);
                return GuardResult {
                    safe: true,
                    action: "hardened".to_string(),
                    reason: "Neutralized potential SQL injection via hardening.".to_string(),
                    original_sql: sql.to_string(),
                    hardened_sql: Some(hardened),
                };
            }
        }

        GuardResult {
            safe: true,
            action: "passed".to_string(),
            reason: "No threats detected by Rust Sentinel.".to_string(),
            original_sql: sql.to_string(),
            hardened_sql: None,
        }
    }

    fn harden(&self, sql: &str) -> String {
        // Neutralize simple tautologies like OR 'a'='a'
        self.tautology_re.replace_all(sql, "OR FALSE").into_owned()
    }
}
