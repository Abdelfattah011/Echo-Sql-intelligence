/**
 * ECHO SQL Language Server Extension for VS Code
 *
 * Provides comprehensive SQL analysis with:
 * - Inline diagnostics (red squiggles) for SQL errors
 * - Code Actions (Quick Fixes) for auto-repairs
 * - Hover documentation for issues
 * - Completion proposals for SQL keywords/functions
 * - Inlay hints for confidence scores
 * - Document symbols for navigation
 * - Semantic highlighting
 */

import * as vscode from 'vscode';
import {
    LanguageClient,
    LanguageClientOptions,
    ServerOptions,
    TransportKind,
    Diagnostic,
    DiagnosticSeverity,
    CompletionItem,
    CompletionItemKind,
    Hover,
    MarkupContent,
    MarkupKind,
    Range,
    DocumentSymbol,
    SymbolKind,
    SymbolInformation,
    CodeAction,
    CodeActionKind,
    TextEdit,
    CancellationToken
} from 'vscode-languageclient';
import {
    analyze,
    Schema,
    SchemaTable,
    SchemaColumn
} from './analyzer';

// --- Global state ---
let client: LanguageClient | undefined;
let diagnosticCollection: vscode.DiagnosticCollection;
let schema: Optional<Schema> = undefined;
let configurationUpdated = false;

// --- Activation ---
export async function activate(context: vscode.ExtensionContext) {
    // Register diagnostic collection
    diagnosticCollection = vscode.DiagnosticCollection.create('echo-diagnostics');
    context.subscriptions.push(diagnosticCollection);

    // Register the language client
    const serverOptions: ServerOptions = {
        run: { command: 'echo-lsp', args: [] },
        debug: { command: 'echo-lsp', args: ['--wait'] }
    };

    const clientOptions: LanguageClientOptions = {
        documentSelector: [{ language: 'sql' }],
        synchronize: {
            file: true,
            configuration: true
        },
        initializeOptions: {
            // Pass any initialization options here
        }
    };

    client = new LanguageClient(
        'echo-lsp',
        'ECHO SQL Language Server',
        serverOptions,
        clientOptions
    );

    // Start the client
    client.start().catch(err => {
        vscode.window.showErrorMessage(`ECHO LSP failed to start: ${err}`);
    });

    // Push initial diagnostics
    diagnosticCollection.set(vscode.Uri.parse('untitled:', true), []);

    // Listen for configuration changes
    context.subscriptions.push(
        vscode.commands.registerCommand('echo.analyzeFile', async () => {
            const editor = vscode.window.activeTextEditor;
            if (editor && editor.document.languageId === 'sql') {
                await analyzeDocument(editor.document);
            }
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('echo.analyzeSelection', async () => {
            const editor = vscode.window.activeTextEditor;
            if (editor && editor.document.languageId === 'sql') {
                const selection = editor.selection;
                const selectedText = editor.document.getText(selection);
                await analyzeText(selectedText, editor.document.uri);
            }
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('echo.showReport', async () => {
            // Show the investigation report in a panel
            const editor = vscode.window.activeTextEditor;
            if (editor && editor.document.languageId === 'sql') {
                const document = editor.document;
                const analysis = await analyzeDocument(document);
                showReportPanel(analysis, document);
            }
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('echo.applyFix', async () => {
            const editor = vscode.window.activeTextEditor;
            if (editor && editor.document.languageId === 'sql') {
                await applySuggestedFix(editor.document);
            }
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('echo.openScoreboard', async () => {
            // Open the benchmark scoreboard
            vscode.commands.executeCommand('echo-explorer.openView', 'echo.scoreboardView');
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('echo.clearDiagnostics', async () => {
            diagnosticCollection.clear();
        })
    );

    // Listen for configuration changes
    context.subscriptions.push(
        vscode.workspace.onDidChangeConfiguration(async (e) => {
            if (e.affectsConfiguration('echo')) {
                configurationUpdated = true;
                // Re-analyze if needed
                const editor = vscode.window.activeTextEditor;
                if (editor && editor.document.languageId === 'sql') {
                    // Will be handled by the language server
                }
            }
        })
    );

    // Listen for text document changes
    context.subscriptions.push(
        vscode.workspace.onDidOpenTextDocument(async (document) => {
            if (document.languageId === 'sql') {
                await analyzeDocument(document);
            }
        })
    );

    context.subscriptions.push(
        vscode.workspace.onDidChangeTextDocument(async (e) => {
            if (e.document.languageId === 'sql') {
                // Debounced re-analysis
                await new Promise(resolve => setTimeout(resolve, 300));
                await analyzeDocument(e.document);
            }
        })
    );

    context.subscriptions.push(
        vscode.workspace.onDidCloseTextDocument(async (document) => {
            if (document.languageId === 'sql') {
                diagnosticCollection.delete(document.uri);
            }
        })
    );

    // Register inlay hints provider
    context.subscriptions.push(
        vscode.languages.registerInlayHintProvider(
            { language: 'sql' },
            {
                provideInlayHints: async (document, range, token) => {
                    return provideInlayHints(document, token);
                }
            }
        )
    );

    // Register hover provider
    context.subscriptions.push(
        vscode.languages.registerHoverProvider(
            { language: 'sql' },
            {
                provideHover: async (document, position, token) => {
                    return provideHover(document, position, token);
                }
            }
        )
    );

    // Register document symbol provider
    context.subscriptions.push(
        vscode.languages.registerDocumentSymbolProvider(
            { language: 'sql' },
            {
                provideDocumentSymbols: async (document, token) => {
                    return provideDocumentSymbols(document, token);
                }
            }
        )
    );

    // Register completion provider
    context.subscriptions.push(
        vscode.languages.registerCompletionProvider(
            { language: 'sql' },
            {
                provideCompletionItems: async (document, position, token) => {
                    return provideCompletionItems(document, position, token);
                }
            }
        )
    );

    // Register code action provider
    context.subscriptions.push(
        vscode.languages.registerCodeActionProvider(
            { language: 'sql' },
            {
                provideCodeActions: async (document, range, context, token) => {
                    return provideCodeActions(document, range, context, token);
                }
            }
        )
    );

    vscode.window.withProgress({
        location: vscode.ProgressLocation.Notification,
        title: "ECHO SQL LSP activating..."
    }, async () => {
        // Initial analysis
        const editor = vscode.window.activeTextEditor;
        if (editor && editor.document.languageId === 'sql') {
            await analyzeDocument(editor.document);
        }
    });

    vscode.window.setStatusBarMessage('ECHO SQL LSP active', 5000);
}

// --- Inlay Hints ---

interface InlayHint {
    position: vscode.Position;
    label: string | vscode.Range[];
    kind?: vscode.InlayHintKind;
    tooltip?: string;
}

async function provideInlayHints(document: vscode.TextDocument, token: vscode.CancellationToken): Promise<InlayHint[]> {
    if (!configurationUpdated && !vscode.workspace.getConfiguration('echo').get<boolean>('echo.enableInlayHints')) {
        return [];
    }

    const sql = document.getText();
    const hints: InlayHint[] = [];

    try {
        const issues = analyze(sql, undefined, 'duckdb'); // Will use schema from config if available

        // Add confidence score hints for each issue
        issues.forEach((issue, index) => {
            if (issue.fixed_sql && issue.fix_confidence) {
                const line = issue.line || 1;
                const col = issue.column || 1;
                const position = document.positionAt(document.lineOffset + col - 1); // Simplified

                hints.push({
                    position: document.positionAt(line - 1, col),
                    label: [`confidence: ${Math.round(issue.fix_confidence * 100)}%`],
                    kind: vscode.InlayHintKind.Text,
                    tooltip: issue.message
                });
            }
        });
    } catch (err) {
        vscode.window.showErrorMessage(`Analysis error: ${err}`);
    }

    return hints;
}

// --- Hover Documentation ---

async function provideHover(document: vscode.TextDocument, position: vscode.Position, token: vscode.CancellationToken): Promise<Hover | null> {
    const word = document.getWordAtPosition(position);
    if (!word) {
        return null;
    }

    const range = document.getWordRangeAtPosition(position);
    if (!range) {
        return null;
    }

    const sql = document.getText();
    const issues = analyze(sql, undefined, 'duckdb');

    // Find issues related to this word
    const relatedIssues = issues.filter(issue =>
        issue.message.toLowerCase().includes(word.text.toLowerCase()) ||
        issue.fixed_sql?.toLowerCase().includes(word.text.toLowerCase())
    );

    if (relatedIssues.length === 0) {
        return null;
    }

    const markdownContent = relatedIssues.map(issue => {
        return `**${issue.code}** (${issue.severity})\n${issue.message}\n\nFix confidence: ${Math.round(issue.fix_confidence * 100)}%\n\n${issue.fixed_sql || 'No automatic fix available'}`;
    }).join('\n---\n');

    return {
        range,
        contents: [
            {
                kind: MarkupKind.Markdown,
                value: markdownContent
            }
        ]
    };
}

// --- Document Symbols ---

async function provideDocumentSymbols(document: vscode.TextDocument, token: vscode.CancellationToken): Promise<(DocumentSymbol | SymbolInformation)[] | null> {
    const sql = document.getText();
    const symbols: (DocumentSymbol | SymbolInformation)[] = [];

    // Parse SQL to find tables, columns, and statements
    const statements = parseSqlStatements(sql);

    statements.forEach((stmt, i) => {
        // Add statement symbols
        symbols.push({
            name: stmt.type,
            kind: SymbolKind.Function,
            range: stmt.range,
            selectionRange: stmt.range
        });

        // Add table references if available
        if (stmt.tables) {
            stmt.tables.forEach((table: { name: string; range: vscode.Range }) => {
                symbols.push({
                    name: table.name,
                    kind: SymbolKind.Class,
                    range: table.range,
                    selectionRange: table.range
                });
            });
        }
    });

    return symbols.length > 0 ? symbols : null;
}

// --- Completion Items ---

async function provideCompletionItems(document: vscode.TextDocument, position: vscode.Position, token: vscode.CancellationToken): Promise<CompletionItem[] | null> {
    const linePrefix = document.lineAt(position.line).text.substr(0, position.character);
    const word = document.getWordAtPosition(position);

    if (!word) {
        return null;
    }

    const sql = document.getText();
    const completions: CompletionItem[] = [];

    // SQL keywords
    const sqlKeywords = [
        'SELECT', 'FROM', 'WHERE', 'GROUP', 'BY', 'ORDER', 'LIMIT', 'OFFSET',
        'JOIN', 'LEFT', 'RIGHT', 'INNER', 'OUTER', 'CROSS', 'NATURAL',
        'UNION', 'INTERSECT', 'EXCEPT', 'ALL', 'DISTINCT',
        'AS', 'ON', 'USING', 'INSERT', 'INTO', 'VALUES', 'UPDATE', 'SET',
        'DELETE', 'FROM', 'CREATE', 'DROP', 'ALTER', 'TRUNCATE', 'VIEW',
        'EXPLAIN', 'DESCRIBE', 'SHOW', 'TABLE', 'INDEX', 'INDEXES',
        'PRIMARY', 'KEY', 'FOREIGN', 'REFERENCES', 'CONSTRAINT',
        'NULL', 'NOT', 'IS', 'BETWEEN', 'LIKE', 'ILIKE',
        'CASE', 'WHEN', 'THEN', 'ELSE', 'END',
        'WITH', 'RECURSIVE', 'CTE',
        'HAVING', 'FETCH', 'NEXT', 'ONLY', 'FIRST', 'ROW', 'ROWS',
        'PARTITION', 'OVER', 'PARTITION BY', 'WINDOW'
    ];

    // Check if the word is a prefix for a keyword
    const upperWord = word.text.toUpperCase();
    if (sqlKeywords.some(kw => kw.startsWith(upperWord))) {
        sqlKeywords
            .filter(kw => kw.startsWith(upperWord))
            .forEach(kw => {
                completions.push({
                    label: kw,
                    kind: CompletionItemKind.Keyword,
                    detail: `SQL keyword: ${kw}`,
                    documentation: `Standard SQL keyword`
                });
            });
    }

    // Function completions (common SQL functions)
    const sqlFunctions = [
        'COUNT', 'SUM', 'AVG', 'MIN', 'MAX', 'COALESCE', 'NULLIF',
        'CAST', 'CONCAT', 'SUBSTRING', 'LEFT', 'RIGHT', 'LENGTH',
        'ROUND', 'CEIL', 'FLOOR', 'ABS', 'COALESCE', 'IFNULL',
        'GREATEST', 'LEAST', 'GENERATE', 'ROW_NUMBER', 'RANK',
        'DENSE_RANK', 'LAG', 'LEAD', 'NTILE', 'ROW_NUMBER',
        'EXTRACT', 'DATE', 'TIME', 'TIMESTAMP', 'CURRENT_DATE',
        'CURRENT_TIME', 'CURRENT_TIMESTAMP', 'SESSIONTIMEZONE',
        'TO_CHAR', 'TO_DATE', 'TO_TIMESTAMP', 'NVL', 'ISNULL',
        'COALESCE', 'DECODE', 'CASE', 'NULLIF'
    ];

    if (word.text.toUpperCase().startsWith('') && /^[a-zA-Z_]$/.test(word.text) || /^[a-zA-Z_][a-zA-Z0-9_]*$/.test(word.text)) {
        sqlFunctions
            .filter(fn => fn.toUpperCase().startsWith(word.text.toUpperCase()))
            .forEach(fn => {
                completions.push({
                    label: fn,
                    kind: CompletionItemKind.Function,
                    detail: `SQL function: ${fn}`,
                    documentation: `Common SQL function`
                });
            });
    }

    // Table/column completions (if schema available)
    if (vscode.workspace.getConfiguration('echo').get<string>('echo.schemaPath')) {
        // Load schema and provide completions
        // ...
    }

    return completions.length > 0 ? completions : null;
}

// --- Code Actions ---

async function provideCodeActions(document: vscode.TextDocument, range: vscode.Range, context: vscode.CodeActionContext, token: vscode.CancellationToken): Promise<(CodeAction | null)[]> {
    const sql = document.getText();
    const actions: CodeAction[] = [];

    try {
        const issues = analyze(sql, undefined, 'duckdb');

        // Generate code actions for each issue with a fix
        issues
            .filter(issue => issue.fixed_sql && issue.fix_confidence >= 0.75)
            .forEach(issue => {
                const action: CodeAction = {
                    title: `Fix: ${issue.message}`,
                    kind: CodeActionKind.QuickFix,
                    command: 'echo.applyFix', // Will be handled differently
                    properties: {
                        fixedSql: issue.fixed_sql,
                        issueCode: issue.code
                    },
                    disabled: false,
                    forceAnonymized: false
                };

                // Add diagnostics info
                action.tooltip = `Fix confidence: ${Math.round(issue.fix_confidence * 100)}%`;
                action.description = issue.message;

                actions.push(action);
            });
    } catch (err) {
        vscode.window.showErrorMessage(`Code action error: ${err}`);
    }

    return actions;
}

// --- Semantic Highlighting ---

// This will be handled by the language server's token modifiers

// --- Main Analysis Function ---

async function analyzeDocument(document: vscode.TextDocument): Promise<void> {
    const sql = document.getText();
    const config = vscode.workspace.getConfiguration('echo');

    const enabled = config.get<boolean>('echo.enabled');
    const dialect = config.get<string>('echo.dialect') || 'duckdb';
    const schemaPath = config.get<string>('echo.schemaPath') || '';
    const severity = config.get<string>('echo.diagnosticSeverity');

    if (!enabled) {
        diagnosticCollection.delete(document.uri);
        return;
    }

    let schema: Optional<Schema> = undefined;
    if (schemaPath) {
        // Load schema from file
        try {
            // @ts-ignore
            const schemaDoc = vscode.workspace.openTextDocument(schemaPath);
            // Parse CREATE TABLE statements
            // @ts-ignore
            const content = schemaDoc.getText();
            // Simple parsing - would need proper schema parser
            schema = parseSchema(content);
        } catch (err) {
            vscode.window.showWarningMessage(`Could not load schema from ${schemaPath}`);
        }
    }

    try {
        const issues = analyze(sql, schema, dialect);

        // Convert to VS Code diagnostics
        const diagnostics: vscode.Diagnostic[] = [];

        issues.forEach(issue => {
            const line = Math.max(0, (issue.line || 1) - 1);
            const column = Math.max(0, (issue.column || 1) - 1);

            // Get the actual line text and column position
            const lineText = document.lineAt(line).text;
            const startPos = document.positionAt(lineText.slice(0, column).length);
            const endPos = document.positionAt(lineText.slice(0, column + 50).length); // Rough estimate

            const range = new vscode.Range(startPos.line, startPos.character, endPos.line, endPos.character);

            const diagnostic = new vscode.Diagnostic(
                range,
                issue.message,
                mapSeverity(issue.severity)
            );

            diagnostic.code = issue.code;
            diagnostic.source = 'ECHO';
            diagnostic.severity = mapSeverity(issue.severity);

            // Add fix information if available
            if (issue.fixed_sql) {
                diagnostic.relatedInformation = [
                    {
                        location: {
                            uri: document.uri,
                            range: new vscode.Range(
                                document.positionAt(document.getLineOffset(issue.line || 1) - 1),
                                document.positionAt(document.getLineOffset(issue.line || 1) - 1 + issue.message.length)
                            )
                        },
                        message: `Suggested fix: ${issue.fixed_sql}`
                    }
                ];

                // Set data for code action
                diagnostic.userData = { fixedSql: issue.fixedSql, confidence: issue.fixConfidence };
            }

            diagnostics.push(diagnostic);
        });

        diagnosticCollection.set(document.uri, diagnostics);
    } catch (err) {
        vscode.window.showErrorMessage(`ECHO analysis error: ${err}`);
    }
}

function mapSeverity(severity: string): vscode.DiagnosticSeverity {
    const map: Record<string, vscode.DiagnosticSeverity> = {
        'Critical': vscode.DiagnosticSeverity.Error,
        'High': vscode.DiagnosticSeverity.Error,
        'Medium': vscode.DiagnosticSeverity.Warning,
        'Low': vscode.DiagnosticSeverity.Information,
        'Hint': vscode.DiagnosticSeverity.Hint
    };
    return map[severity] || vscode.DiagnosticSeverity.Warning;
}

function parseSchema(schemaText: string): Schema {
    // Simple schema parser - would need proper implementation
    // This is a placeholder
    return {
        tables: new Map(),
        isEmpty: true
    };
}

// --- Utility Functions ---

async function applySuggestedFix(document: vscode.TextDocument): Promise<void> {
    // Get the current diagnostic
    const diagnostics = diagnosticCollection.get(document.uri);
    if (!diagnostics || diagnostics.length === 0) {
        vscode.window.showInformationMessage('No issues to fix.');
        return;
    }

    // Find the first actionable diagnostic
    const diagnostic = diagnostics.find(d => d.userData?.fixedSql);
    if (!diagnostic) {
        vscode.window.showInformationMessage('No auto-fix available for current issues.');
        return;
    }

    const editor = vscode.window.activeTextEditor;
    if (!editor) return;

    const newText = diagnostic.userData.fixedSql;
    const edit = new vscode.Edit(editor.document);

    // Determine the range to replace
    const range = getDiagnosticRange(diagnostic, editor.document);
    if (range) {
        edit.replace(range, newText);
        editor.edit(edit);
    }

    // Re-analyze after fix
    await analyzeDocument(editor.document);
}

function getDiagnosticRange(diagnostic: vscode.Diagnostic, document: vscode.TextDocument): vscode.Range | undefined {
    // Try to extract range from userData or create a reasonable range
    if (diagnostic.userData?.fixedSqlRange) {
        return diagnostic.userData.fixedSqlRange;
    }

    // Fall back to showing the issue message as the range
    const message = diagnostic.message;
    const start = document.positionAt(0);
    const end = document.positionAt(document.getText().indexOf(message));

    if (end.line >= start.line) {
        return new vscode.Range(start.line, start.character, end.line, end.character);
    }

    return undefined;
}

async function analyzeText(text: string, uri: vscode.Uri): Promise<void> {
    // Analyze arbitrary text (e.g., from selection)
    const document = vscode.TextDocumenturi.create(uri);
    // ... similar to analyzeDocument
}

// Export for testing
export {
    analyzeDocument,
    provideInlayHints,
    provideHover,
    provideDocumentSymbols,
    provideCompletionItems,
    provideCodeActions
};