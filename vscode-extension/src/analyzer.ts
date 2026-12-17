/**
 * ECHO SQL Analyzer - VS Code Integration Module
 *
 * Wraps the Echo SQL analyzer to provide:
 * - Syntax and semantic validation
 * - Issue detection with fix suggestions
 * - Confidence scoring
 * - Schema-aware analysis
 */

import {
    analyze,
    Schema,
    analyze as echoAnalyze,
    Issue as EchoIssue
} from './echo-analyzer';

// --- Schema Types ---

export interface SchemaTable {
    name: string;
    columns: SchemaColumn[];
}

export interface SchemaColumn {
    name: string;
    type: string;
}

export interface Schema {
    tables: Map<string, SchemaTable>;
    isEmpty: boolean;
    hasColumn: (tableName: string, columnName: string) => boolean;
    table: (tableName: string) => SchemaTable | undefined;
}

// --- Analysis Result ---

export interface AnalysisResult {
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
}

// --- Main Analyzer Class ---

export class EchoSQLAnalyzer {
    private schema: Schema | undefined;
    private dialect: string;
    private config: vscode.WorkspaceConfiguration;

    constructor(dialect: string = 'duckdb', config?: vscode.WorkspaceConfiguration) {
        this.dialect = dialect;
        this.config = config || vscode.workspace.getConfiguration('echo');
        this.schema = this.loadSchema();
    }

    /** Load schema from configured path */
    private loadSchema(): Schema | undefined {
        const schemaPath = this.config.get<string>('echo.schemaPath');
        if (!schemaPath) {
            return undefined;
        }

        try {
            // @ts-ignore - vscode API
            const doc = vscode.workspace.openTextDocument(schemaPath);
            const content = doc.getText();
            return this.parseSchema(content);
        } catch (err) {
            vscode.window.showWarningMessage(`Could not load schema from ${schemaPath}`);
            return undefined;
        }
    }

    /** Parse schema text into Schema object */
    private parseSchema(content: string): Schema {
        const tables = new Map<string, SchemaTable>();
        const lines = content.split('\n');
        let currentTable: string | null = null;
        let currentColumns: SchemaColumn[] = [];

        for (const line of lines) {
            const trimmed = line.trim();

            // Match CREATE TABLE statements
            const tableMatch = trimmed.match(/^CREATE\s+TABLE\s+(`?|")?(\w+)(`?|")?/i);
            if (tableMatch) {
                // Save previous table
                if (currentTable) {
                    tables.set(currentTable, { name: currentTable, columns: currentColumns });
                }
                currentTable = tableMatch[2];
                currentColumns = [];
                continue;
            }

            // Match column definitions: "column_name TYPE"
            const columnMatch = trimmed.match(/^(\w+)\s+(\w+(?:\(\d+(?:,\s*\d+\))?\))?)/i);
            if (columnMatch && currentTable) {
                currentColumns.push({
                    name: columnMatch[1],
                    type: columnMatch[2]
                });
            }
        }

        // Save last table
        if (currentTable) {
            tables.set(currentTable, { name: currentTable, columns: currentColumns });
        }

        const isEmpty = tables.size === 0;
        return {
            tables,
            isEmpty,
            hasColumn: (tableName: string, columnName: string): boolean => {
                const table = tables.get(tableName);
                if (!table) return false;
                return table.columns.some(c => c.name.toLowerCase() === columnName.toLowerCase());
            },
            table: (tableName: string): SchemaTable | undefined => {
                return tables.get(tableName);
            }
        };
    }

    /** Analyze SQL and return structured result */
    analyze(sql: string): AnalysisResult {
        if (!sql || sql.trim().length === 0) {
            return {
                status: 'error',
                errors: [],
                fixedQuery: sql,
                appliedFixes: [],
                remainingIssues: [],
                suggestions: [],
                validation: { status: 'error', detail: 'SQL is empty' },
                confidence: 0,
                requiresSchema: false,
                needsInput: []
            };
        }

        try {
            // Use Echo's analyzer
            const result = echoAnalyze(sql, this.schema, this.dialect);

            // Transform Echo issues to our format
            const echoIssues: EchoIssue[] = result.errors;

            // Calculate confidence based on applied fixes
            const appliedFixes = result.applied_fixes || [];
            const confidence = appliedFixes.length > 0
                ? Math.min([...appliedFixes.map((f: any) => f.fix_confidence || 0), 1.0].reduce((a, b) => Math.min(a, b), 1.0))
                : 1.0;

            // Build suggestions from remaining issues
            const suggestions: EchoIssue[] = result.suggestions || [];

            // Build validation result
            let validation = result.validation || { status: 'unavailable' };
            if (!validation.detail && result.fixed_query !== sql) {
                validation = { status: 'valid', method: 'echo-repair' };
            } else if (result.status === 'ok' && !appliedFixes.some(f => f.fixed_sql)) {
                validation = { status: 'valid_syntax', method: 'echo-parse' };
            }

            // Transform errors
            const errors = echoIssues.map((issue: EchoIssue) => ({
                code: issue.code,
                category: issue.category,
                severity: issue.severity,
                message: issue.message,
                confirmed: issue.confirmed,
                line: issue.line,
                column: issue.column,
                fixed_sql: issue.fixed_sql,
                fix_confidence: issue.fix_confidence || 0,
                fix_note: issue.fix_note,
                needs_input: issue.needs_input,
                source: issue.source
            }));

            return {
                status: result.status,
                errors,
                fixedQuery: result.fixed_query || sql,
                appliedFixes,
                remainingIssues: result.remaining_issues || [],
                suggestions,
                validation,
                confidence,
                requiresSchema: result.requires_schema || this.schema?.isEmpty || false,
                needsInput: result.needs_input || []
            };
        } catch (err) {
            vscode.window.showErrorMessage(`ECHO analysis failed: ${err}`);

            return {
                status: 'error',
                errors: [],
                fixedQuery: sql,
                appliedFixes: [],
                remainingIssues: [],
                suggestions: [],
                validation: { status: 'error', detail: String(err) },
                confidence: 0,
                requiresSchema: false,
                needsInput: []
            };
        }
    }

    /** Get diagnostics for a document */
    getDiagnostics(document: vscode.TextDocument): vscode.Diagnostic[] {
        const sql = document.getText();
        const result = this.analyze(sql);

        const diagnostics: vscode.Diagnostic[] = [];

        result.errors.forEach((issue: any) => {
            // Determine range based on line/column info
            let range: vscode.Range;

            if (issue.line && issue.column) {
                const lineText = document.lineAt(issue.line - 1).text;
                const startPos = document.positionAt(lineText.slice(0, issue.column - 1).length);
                const endPos = document.positionAt(lineText.slice(0, Math.min(issue.column + 50, lineText.length)).length);
                range = new vscode.Range(startPos.line, startPos.character, endPos.line, endPos.character);
            } else {
                // Fallback: show entire line
                const line = issue.line ? issue.line - 1 : 0;
                range = document.lineAt(line).range;
            }

            const severity = this.mapSeverity(issue.severity);

            const diagnostic = new vscode.Diagnostic(
                range,
                issue.message,
                severity
            );

            diagnostic.code = issue.code;
            diagnostic.source = 'ECHO';
            diagnostic.severity = severity;

            // Add fix-related information
            if (issue.fixed_sql) {
                diagnostic.relatedInformation = [
                    {
                        location: {
                            uri: document.uri,
                            range: new vscode.Range(
                                document.positionAt(document.getLineOffset(issue.line || 1) - 1),
                                document.positionAt(document.getLineOffset(issue.line || 1) - 1 + 100)
                            )
                        },
                        message: `Suggested fix (confidence: ${Math.round((issue.fix_confidence || 0) * 100)}%): ${issue.fixed_sql}`
                    }
                ];

                // Set data for code action activation
                (diagnostic as any).userData = {
                    fixedSql: issue.fixed_sql,
                    confidence: issue.fix_confidence || 0,
                    issueCode: issue.code
                };
            }

            diagnostics.push(diagnostic);
        });

        return diagnostics;
    }

    /** Map Echo severity to VS Code DiagnosticSeverity */
    private mapSeverity(severity: string): vscode.DiagnosticSeverity {
        const map: Record<string, vscode.DiagnosticSeverity> = {
            'Critical': vscode.DiagnosticSeverity.Error,
            'High': vscode.DiagnosticSeverity.Error,
            'Medium': vscode.DiagnosticSeverity.Warning,
            'Low': vscode.DiagnosticSeverity.Information,
            'Hint': vscode.DiagnosticSeverity.Hint
        };
        return map[severity] || vscode.DiagnosticSeverity.Warning;
    }

    /** Get code actions for diagnostics */
    getCodeActions(document: vscode.TextDocument, diagnostic: vscode.Diagnostic): vscode.CodeAction | undefined {
        const userData = (diagnostic as any).userData;
        if (!userData?.fixedSql) {
            return undefined;
        }

        const action: vscode.CodeAction = {
            title: `Fix: ${userData.issueCode || 'SQL Issue'}`,
            kind: vscode.CodeActionKind.QuickFix,
            command: 'echo.applyFix',
            arguments: [document, diagnostic],
            disabled: false,
            forceAnonymized: false
        };

        action.tooltip = `Fix confidence: ${Math.round(userData.confidence * 100)}%`;
        action.description = `Apply fix for ${userData.issueCode || 'issue'}`;

        return action;
    }

    /** Get hover information for a position */
    getHover(document: vscode.TextDocument, position: vscode.Position): vscode.Hover | undefined {
        const word = document.getWordAtPosition(position);
        if (!word) {
            return undefined;
        }

        const range = document.getWordRangeAtPosition(position);
        if (!range) {
            return undefined;
        }

        const sql = document.getText();
        const result = this.analyze(sql);

        // Find issues related to this word
        const relatedIssues = result.errors.filter((issue: any) =>
            issue.message.toLowerCase().includes(word.text.toLowerCase()) ||
            (issue.fixed_sql && issue.fixed_sql.toLowerCase().includes(word.text.toLowerCase()))
        );

        if (relatedIssues.length === 0) {
            return undefined;
        }

        const markdownLines: string[] = [];

        relatedIssues.forEach((issue: any) => {
            markdownLines.push(`**${issue.code}** (${issue.severity})`);
            markdownLines.push(issue.message);
            if (issue.fixed_sql) {
                markdownLines.push(`\n*Fix:* \`${issue.fixed_sql}\*`);
            }
            markdownLines.push(`\n*Confidence:* ${Math.round((issue.fix_confidence || 0) * 100)}%`);
            markdownLines.push('---');
        });

        return {
            range,
            contents: [{
                kind: vscode.MarkupKind.Markdown,
                value: markdownLines.join('\n')
            }]
        };
    }

    /** Get document symbols for outline view */
    getDocumentSymbols(document: vscode.TextDocument): (vscode.DocumentSymbol | vscode.SymbolInformation)[] {
        const sql = document.getText();
        const symbols: (vscode.DocumentSymbol | vscode.SymbolInformation)[] = [];

        // Parse SQL statements
        const statements = this.parseStatements(sql);

        statements.forEach((stmt, i) => {
            // Add statement symbols
            symbols.push({
                name: stmt.type,
                kind: vscode.SymbolKind.Function,
                detail: stmt.detail || '',
                range: stmt.range,
                selectionRange: stmt.range
            });

            // Add table references
            if (stmt.tables) {
                stmt.tables.forEach((table: { name: string; range: vscode.Range }) => {
                    symbols.push({
                        name: table.name,
                        kind: vscode.SymbolKind.Class,
                        detail: 'SQL Table',
                        range: table.range,
                        selectionRange: table.range
                    });
                });
            }
        });

        return symbols;
    }

    /** Parse SQL into statements */
    private parseStatements(sql: string): Array<{
        type: string;
        detail: string;
        range: vscode.Range;
        tables?: Array<{ name: string; range: vscode.Range }>;
    }> {
        const statements: Array<{
            type: string;
            detail: string;
            range: vscode.Range;
            tables?: Array<{ name: string; range: vscode.Range }>;
        }> = [];

        // Simple statement splitting on semicolons
        const statementsText = sql.split(';').filter(s => s.trim().length > 0);

        statementsText.forEach((stmtText, i) => {
            const trimmed = stmtText.trim();
            if (trimmed.length === 0) return;

            // Determine statement type
            const upper = trimmed.toUpperCase();
            let type: string;
            let detail: string;

            if (upper.startsWith('SELECT')) {
                type = 'SELECT';
                detail = 'Query statement';
            } else if (upper.startsWith('INSERT')) {
                type = 'INSERT';
                detail = 'Data insertion';
            } else if (upper.startsWith('UPDATE')) {
                type = 'UPDATE';
                detail = 'Data update';
            } else if (upper.startsWith('DELETE')) {
                type = 'DELETE';
                detail = 'Data deletion';
            } else if (upper.startsWith('CREATE')) {
                type = 'CREATE';
                detail = 'Object creation';
            } else if (upper.startsWith('DROP')) {
                type = 'DROP';
                detail = 'Object removal';
            } else if (upper.startsWith('ALTER')) {
                type = 'ALTER';
                detail = 'Object modification';
            } else {
                type = 'UNKNOWN';
                detail = 'Unknown statement';
            }

            // Estimate range (column-based, rough)
            const startCol = sql.indexOf(trimmed);
            const endCol = startCol + trimmed.length;

            statements.push({
                type,
                detail,
                range: new vscode.Range(i, startCol, i, endCol),
                tables: this.extractTablesFromStatement(trimmed)
            });
        });

        return statements;
    }

    /** Extract table names from a statement (simple heuristic) */
    private extractTablesFromStatement(statement: string): Array<{ name: string; range: vscode.Range }> {
        const tables: Array<{ name: string; range: vscode.Range }> = [];
        const upper = statement.toUpperCase();

        // Look for FROM clause tables
        const fromMatch = statement.match(/\bFROM\s+(`?|")?(\w+)(\??`?"?)?/i);
        if (fromMatch) {
            const tableName = fromMatch[2];
            const start = fromMatch.index + fromMatch[0].indexOf(fromMatch[2]);
            const end = start + tableName.length;
            tables.push({
                name: tableName,
                range: new vscode.Range(0, start, 0, end) // Simplified
            });
        }

        // Look for JOIN tables
        const joinMatches = statement.match(/\bJOIN\s+(`?|")?(\w+)(\??`?"?)?/gi);
        if (joinMatches) {
            for (const match of joinMatches) {
                const tableName = match.replace(/JOIN\s+/i, '').trim().replace(/(`|")/g, '').trim();
                if (tableName && !tables.some(t => t.name === tableName)) {
                    tables.push({
                        name: tableName,
                        range: new vscode.Range(0, 0, 0, 0) // Simplified
                    });
                }
            }
        }

        return tables;
    }
}