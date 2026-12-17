// Test script to verify Echo analyzer works with sample SQL

const { analyze } = require('./Engine/analyzer');

const sampleSql = `
CREATE TABLE orders (
    order_id INT,
    customer_id INT,
    amount DECIMAL(10, 2),
    order_date DATE
);

CREATE TABLE customers (
    customer_id INT,
    customer_name VARCHAR(100),
    city VARCHAR(50)
);

SELECT o.order_id, o.amount, c.customer_name
FROM orders o
JOIN customers c

SELECT o.customer_id, SUM(o.amount) AS total
FROM orders o
GROUP BY o.customer_id
ORDER BY total DESC
`;

try {
    const result = analyze(sampleSql, undefined, 'duckdb');
    console.log('=== Analysis Result ===');
    console.log('Status:', result.status);
    console.log('Errors:', result.errors.length);
    console.log('Fixed Query:', result.fixedQuery?.substring(0, 200) || 'N/A');
    console.log('Applied Fixes:', result.appliedFixes.length);
    console.log('Remaining Issues:', result.remainingIssues.length);
    console.log('Suggestions:', result.suggestions.length);
    console.log('Validation:', JSON.stringify(result.validation));
    console.log('Confidence:', result.confidence);
    console.log('Requires Schema:', result.requiresSchema);
    console.log('Needs Input:', result.needsInput);

    console.log('\n=== Errors Details ===');
    result.errors.forEach((err, i) => {
        console.log(`\nError ${i + 1}:`);
        console.log(`  Code: ${err.code}`);
        console.log(`  Category: ${err.category}`);
        console.log(`  Severity: ${err.severity}`);
        console.log(`  Message: ${err.message}`);
        console.log(`  Line: ${err.line}`);
        console.log(`  Column: ${err.column}`);
        console.log(`  Fixed SQL: ${err.fixed_sql || 'N/A'}`);
        console.log(`  Fix Confidence: ${err.fix_confidence}`);
        console.log(`  Needs Input: ${err.needs_input || 'N/A'}`);
    });

    console.log('\n=== Suggestions Details ===');
    result.suggestions.forEach((sug, i) => {
        console.log(`\nSuggestion ${i + 1}:`);
        console.log(`  Code: ${sug.code}`);
        console.log(`  Message: ${sug.message}`);
        console.log(`  Fixed SQL: ${sug.fixed_sql || 'N/A'}`);
        console.log(`  Confidence: ${sug.fix_confidence}`);
    });

} catch (err) {
    console.error('Analysis failed:', err);
    process.exit(1);
}
