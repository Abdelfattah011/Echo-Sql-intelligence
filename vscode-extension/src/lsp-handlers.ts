/**
 * ECHO SQL LSP Handlers
 *
 * Contains all the Language Server Protocol handlers for the ECHO extension:
 * - Initialization
 * - Text document synchronization
 * - Diagnostic Provision
 * - Completion
 * - Hover
 * - Document Symbols
 * - Code Actions
 * - Inlay Hints
 */

import {
    LanguageServerConnection,
    InitializeParams,
    initialized,
    DidOpenTextDocumentParams,
    DidChangeTextDocumentParams,
    DidCloseTextDocumentParams,
    PublishDiagnosticsParams,
    CompletionParams,
    HoverParams,
    DocumentSymbolParams,
    CodeActionParams,
    InlayHintParams
} from 'vscode-languageserver';
import {
    TextDocument,
    Position,
    Range,
    VersionedTextDocumentIdentifier
} from 'vscode-languageserver-textdocument';
import { EchoSQLAnalyzer, EchoIssue, AnalysisOptions } from './analyzer';
import { analyze, EchoSQLAnalyzer as EchoAnalyzerClass } from './echo-analyzer';

// --- Language Server Connection ---

let connection: LanguageServerConnection;
let analyzer: EchoSQLAnalyzer;

// --- Initialize Handler ---

async function handleInitialize(params: InitializeParams): Promise<any> {
    const capabilities = {
        textDocumentSync: TextDocumentSyncKind.Incremental,
        completionProvider: {
            resolveProvider: true,
            triggerCharacters: [' ', '.', ',']
        },
        hoverProvider: true,
        documentSymbolProvider: true,
        codeActionProvider: true,
        inlayHintProvider: {
            resolveProvider: true
        },
        semanticTokensProvider: {
            legend: {
                tokenTypes: ['keyword', 'modifier', 'name', 'namespace', 'number', 'string', 'comment'],
                tokenModifiers: ['declaration', 'definition', 'readonly', 'static', 'deprecated', 'abstract', 'async', 'modification', 'documentation']
            },
            full: false
        }
    };

    // Initialize the analyzer with configuration
    const config = params.workspaceFolders?.length
        ? params.workspaceFolders[0].workspaceSettings?.echo || {}
        : {};

    analyzer = new EchoSQLAnalyzer(
        config.dialect || 'duckdb',
        vscode?.workspace?.getConfiguration?.('echo')
    );

    return {
        capabilities,
        serverInfo: {
            name: 'ECHO SQL Language Server',
            version: '1.0.0'
        }
    };
}

// --- Initialized Handler ---

function handleInitialized(params: initialized): void {
    // Registration completed
}

// --- Did Open Text Document Handler ---

async function handleDidOpen(params: DidOpenTextDocumentParams): Promise<void> {
    const document = params.textDocument;
    const sql = document.text;

    // Analyze the new document
    const diagnostics = analyzer.getDiagnostics(document);

    // Publish diagnostics
    connection.publishDiagnostics({
        uri: document.uri,
        diagnostics
    });
}

// --- Did Change Text Document Handler ---

async function handleDidChange(params: DidChangeTextDocumentParams): Promise<void> {
    const document = params.textDocument;

    // Re-analyze on change
    const diagnostics = analyzer.getDiagnostics(
        // @ts-ignore - create document from uri
        vscode.TextDocumenturi.get(document.uri)
    );

    // Publish updated diagnostics
    connection.publishDiagnostics({
        uri: document.uri,
        diagnostics
    });
}

// --- Did Close Text Document Handler ---

function handleDidClose(params: DidCloseTextDocumentParams): Promise<void> {
    // Clear diagnostics for closed document
    connection.publishDiagnostics({
        uri: params.textDocument.uri,
        diagnostics: []
    });
}

// --- Publish Diagnostics ---

// Handled automatically by the language server connection

// --- Completion Provider ---

async function handleCompletion(params: CompletionParams): Promise<any> {
    const document = params.textDocument;
    const position = params.position;

    // Get the word at position
    const word = document.getWordAtPosition(position);
    if (!word) {
        return null;
    }

    // Get completions from analyzer
    const completions = analyzer.getCompletionSuggestions(document, position);

    return {
        isIncomplete: false,
        items: completions
    };
}

// --- Hover Provider ---

async function handleHover(params: HoverParams): Promise<any> {
    const document = params.textDocument;
    const position = params.position;

    // Get hover information
    const hover = analyzer.getHover(document, position);

    if (!hover) {
        return null;
    }

    return {
        range: hover.range,
        contents: {
            kind: 1 /* MarkupKind.Markdown */,
            value: hover.contents
        }
    };
}

// --- Document Symbols ---

async function handleDocumentSymbols(params: DocumentSymbolParams): Promise<any> {
    const document = params.textDocument;

    // Get document symbols
    const symbols = analyzer.getDocumentSymbols(document);

    return {
        symbols
    };
}

// --- Code Actions ---

async function handleCodeActions(params: CodeActionParams): Promise<any> {
    const document = params.textDocument;
    const range = params.range;
    const context = params.context;

    // Get code actions from analyzer
    const actions = analyzer.getCodeActions(document, range);

    return actions || [];
}

// --- Inlay Hints ---

async function handleInlayHints(params: InlayHintParams): Promise<any> {
    const document = params.textDocument;

    // Get inlay hints
    const hints = analyzer.provideInlayHints(document);

    return hints || [];
}

// --- Text Document Synchronization ---

let hasOpenedDocuments: Set<string> = new Set();

export function setupLanguageServer(conn: LanguageServerConnection): void {
    connection = conn;

    // Register handlers
    connection.onInitialize(handleInitialize);
    connection.onInitialized(handleInitialized);
    connection.onDidOpenTextDocument(handleDidOpen);
    connection.onDidChangeTextDocument(handleDidChange);
    connection.onDidCloseTextDocument(handleDidClose);

    // Register feature providers
    connection.onCompletion(handleCompletion);
    connection.onHover(handleHover);
    connection.onDocumentSymbol(handleDocumentSymbols);
    connection.onCodeAction(handleCodeActions);
    connection.onInlayHint(handleInlayHints);

    vscode?.window?.withProgress?.{
        location: vscode?.ProgressLocation?.Notification,
        title: 'ECHO LSP connecting...'
    };
}