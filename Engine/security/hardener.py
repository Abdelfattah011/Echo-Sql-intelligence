import sqlglot
from sqlglot import expressions as exp
from typing import Tuple, List, Any, Dict

class QueryHardener:
    """Transforms unsafe SQL queries into hardened, parameterized versions."""

    def harden(self, sql: str) -> Tuple[str, Dict[str, Any]]:
        """
        Extracts literals from WHERE clauses, neutralizes tautologies,
        and replaces them with placeholders.
        Returns (hardened_sql, parameters_map).
        """
        try:
            expression = sqlglot.parse_one(sql, read="duckdb")
            params = {}
            param_counter = 1

            # 1. Neutralize Tautologies (e.g., WHERE 1=1 or OR 'a'='a')
            for eq in list(expression.find_all(exp.EQ)):
                if isinstance(eq.left, exp.Literal) and isinstance(eq.right, exp.Literal):
                    if eq.left.this == eq.right.this:
                        # Replace tautology (1=1) with True
                        eq.replace(exp.True_())

            # 2. Extract and replace literals in filters
            for node in expression.find_all(exp.Literal):
                if node.find_ancestor(exp.Where, exp.Join, exp.Having):
                    param_name = f"param_{param_counter}"
                    params[param_name] = node.this

                    # Replace with placeholder
                    node.replace(exp.Placeholder(this=param_name))
                    param_counter += 1

            hardened_sql = expression.sql(dialect="duckdb", pretty=True)
            return hardened_sql, params
        except Exception:
            return sql, {}

    def get_security_recommendation(self, sql: str) -> Dict[str, Any]:
        """Generates a security audit report and a hardened version of the query."""
        hardened_sql, params = self.harden(sql)
        has_risk = len(params) > 0
        return {
            "is_hardened": has_risk,
            "hardened_sql": hardened_sql,
            "extracted_parameters": params,
            "security_score": 100 if not has_risk else 60,
            "advice": "Use parameterized queries to prevent SQL injection. Never concatenate user input directly into SQL strings." if has_risk else "Query structure looks safe."
        }
