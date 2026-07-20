const identifierPattern = /(^id$|\bid\b|identifier|name|smiles)/i;

function visibleColumns(result) {
  const columns = result?.columns || [];
  const relevant = result?.query_columns || [];
  const identifiers = columns.filter((column) => identifierPattern.test(column));
  return [...new Set([...identifiers, ...relevant, ...columns])].slice(0, 8);
}

function displayValue(value) {
  const text = String(value ?? "");
  const isNumeric = /^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(text.trim());
  return !isNumeric && text.length > 6 ? `${text.slice(0, 6)}...` : text;
}

export default function ResultTable({ result, hylosQuery, showQuery = true }) {
  if (!result) return null;

  const columns = visibleColumns(result);
  const rows = result.rows || [];

  return (
    <section className="hylos-result">
      {showQuery && hylosQuery && <pre className="hylos-result-query">{hylosQuery}</pre>}
      <div className="hylos-result-header">
        <h3>Result</h3>
        <span>{result.returned_count ?? rows.length} rows</span>
      </div>
      {rows.length === 0 ? (
        <p className="hylos-result-empty">No candidates matched the Hylos conditions.</p>
      ) : (
        <div className="hylos-result-table-wrap">
          <table>
            <thead>
              <tr>{columns.map((column) => <th key={column}>{column}</th>)}</tr>
            </thead>
            <tbody>
              {rows.map((row, index) => (
                <tr key={index}>
                  {columns.map((column) => (
                    <td key={column} title={String(row[column] ?? "")}>
                      {displayValue(row[column])}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
