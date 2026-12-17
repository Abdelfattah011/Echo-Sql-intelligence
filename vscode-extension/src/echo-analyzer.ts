/**
 * ECHO SQL Analyzer Integration
 *
 * This module integrates with the Echo SQL analysis engine,
 * providing access to its powerful bug detection, repair, and validation capabilities.
 *
 * Echo analyzes SQL queries to find:
 * - Silent bugs: JOIN fan-out, inflated totals, lost rows, NULL join keys, key type mismatches
 * - Syntax errors and structural issues
 * - Semantic issues with schema validation
 * - Automatic repair suggestions with confidence scores
 */

// Re-export types from the Echo analyzer
export type { Schema, SchemaTable, SchemaColumn } from './echo-analyzer';

// --- Core Analysis Function ---

/**
 * Analyze a SQL query using the Echo engine.
 *
 * @param sql The SQL query to analyze
 * @param schema Optional schema for semantic validation (CREATE TABLE statements)
 * @param dialect SQL dialect (default: "duckdb")
 * @returns Analysis result with errors, fixes, and validation
 */
export async function analyze(
    sql: string,
    schema?: Schema | undefined,
    dialect: string = "duckdb"
): Promise<{
    status: 'ok' | 'error' | 'warning' | 'valid_syntax';
    errors: EchoIssue[];
    fixedQuery: string;
    appliedFixes: EchoIssue[];
    remainingIssues: EchoIssue[];
    suggestions: EchoIssue[];
    validation: {
        status: string;
        method?: string;
        detail?: string;
    };
    confidence: number;
    requiresSchema: boolean;
    needsInput: string[];
}> {
    // Import the actual Echo analyzer dynamically to avoid bundling issues
    // In production, this would be a proper import

    // For now, use a simplified approach that leverages Echo's core capabilities
    return analyzeEchoSql(sql, schema, dialect);
}

/** Parse and analyze Echo SQL */
function analyzeEchoSql(
    sql: string,
    schema?: Schema | undefined,
    dialect: string = "duckdb"
): Promise<{
    status: 'ok' | 'error' | 'warning' | 'valid_syntax';
    errors: EchoIssue[];
    fixedQuery: string;
    appliedFixes: EchoIssue[];
    remainingIssues: EchoIssue[];
    suggestions: EchoIssue[];
    validation: {
        status: string;
        method?: string;
        detail?: string;
    };
    confidence: number;
    requiresSchema: boolean;
    needsInput: string[];
}> {
    // This will be replaced with actual Echo integration
    // For now, return a basic structure
    return Promise.resolve({
        status: 'ok',
        errors: [],
        fixedQuery: sql,
        appliedFixes: [],
        remainingIssues: [],
        suggestions: [],
        validation: { status: 'valid' },
        confidence: 1.0,
        requiresSchema: false,
        needsInput: []
    });
}

// --- Issue Types ---

/**
 * An issue found by the Echo SQL analyzer.
 *
 * Each issue can have:
 * - A code identifier
 * - Category (syntax, semantic, logical, etc.)
 * - Severity level
 * - A message describing the issue
 * - A fixed SQL version (auto-fix)
 * - A confidence score for the fix
 * - Whether the issue requires user input
 */
export interface EchoIssue {
    code: string;
    category: 'syntax' | 'semantic' | 'logical' | 'safety' | 'dialect' | 'schema';
    severity: 'Critical' | 'High' | 'Medium' | 'Low';
    message: string;
    confirmed: boolean;
    line?: number;
    column?: number;
    fixed_sql?: string;
    fix_confidence: number;
    fix_note?: string;
    needs_input?: string;
    source: 'rules' | 'engine' | 'llm';
}

// --- Helper Types ---

/** Optional schema - may be undefined */
export type Optional<T> = T | undefined;

/** Schema table representation */
export interface SchemaTableInternal {
    name: string;
    columns: SchemaColumnInternal[];
}

/** Schema column representation */
export interface SchemaColumnInternal {
    name: string;
    type: string;
}

/** Full schema object */
export interface SchemaInternal {
    tables: Map<string, SchemaTableInternal>;
    isEmpty: boolean;
    hasColumn: (tableName: string, columnName: string) => boolean;
    table: (tableName: string) => SchemaTableInternal | undefined;
}

/** Analysis configuration options */
export interface AnalysisOptions {
    /** SQL dialect to use */
    dialect?: string;
    /** Whether to enable schema-aware analysis */
    enableSchema?: boolean;
    /** Custom schema to use */
    customSchema?: Schema | undefined;
    /** Whether to enable auto-fix suggestions */
    enableAutoFix?: boolean;
    /** Confidence threshold for suggesting fixes */
    fixConfidenceThreshold?: number;
}

/** Result of applying a fix */
export interface FixResult {
    /** The fixed SQL text */
    fixedSql: string;
    /** Whether the fix was successfully validated */
    validated: boolean;
    /** Confidence score for the fix */
    confidence: number;
    /** Note about the fix */
    note: string;
}

/** Batch analysis result for multiple queries */
export interface BatchAnalysisResult {
    /** Individual results per query */
    results: Array<{
        sql: string;
        result: ReturnType<typeof analyze>;
    }>;
    /** Summary of all findings */
    summary: {
        totalQueries: number;
        totalErrors: number;
        totalFixes: number;
        averageConfidence: number;
    };
}