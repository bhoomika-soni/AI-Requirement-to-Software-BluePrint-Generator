import { formatBoolean, formatList, toTitleCase } from '@/utils/formatters';
import type {
  AccessRule,
  APIEndpoint,
  DBTable,
  DomainWorkflow,
  Relationship,
  ValidationResult,
} from '@/types/compiler';

// ---------------------------------------------------------------------------
// Layout primitives
// ---------------------------------------------------------------------------
type ResultSectionProps = {
  title: string;
  subtitle?: string;
  children: React.ReactNode;
};

export function Section({ title, subtitle, children }: ResultSectionProps) {
  return (
    <section className="panel result-section">
      <header className="result-section__header">
        <div>
          <p className="eyebrow">Specification</p>
          <h3>{title}</h3>
        </div>
        {subtitle ? <p className="result-section__subtitle">{subtitle}</p> : null}
      </header>
      {children}
    </section>
  );
}

type KeyValueProps = {
  label: string;
  value: string | number | boolean | React.ReactNode;
};

function KeyValue({ label, value }: KeyValueProps) {
  return (
    <div className="kv-row">
      <dt>{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}

export function RecordList({ items }: { items: string[] }) {
  return (
    <div className="tag-list">
      {items.map((item) => (
        <span className="tag" key={item}>
          {item}
        </span>
      ))}
    </div>
  );
}

export function JsonTable({ rows }: { rows: Array<{ label: string; value: string }> }) {
  return (
    <dl className="kv-grid">
      {rows.map((row) => (
        <KeyValue key={row.label} label={row.label} value={row.value} />
      ))}
    </dl>
  );
}

// ---------------------------------------------------------------------------
// Table card
// ---------------------------------------------------------------------------
export function TableCard({ table }: { table: DBTable }) {
  return (
    <article className="table-card">
      <div className="table-card__header">
        <h4>{toTitleCase(table.name)}</h4>
        <span>{table.fields.length} fields</span>
      </div>
      <div className="field-list">
        {table.fields.map((field) => (
          <div className="field-pill" key={`${table.name}.${field.name}`}>
            <strong>{field.name}</strong>
            <span>{field.type}</span>
            <small>{field.required ? 'required' : 'optional'}</small>
            {field.unique ? <em>unique</em> : null}
          </div>
        ))}
      </div>
    </article>
  );
}

// ---------------------------------------------------------------------------
// Endpoint card — realistic response preview
// ---------------------------------------------------------------------------
function formatResponsePreview(schema: Record<string, unknown>): string {
  try {
    // If it has a nested "data" array, show the first item
    if (Array.isArray(schema.data) && schema.data.length > 0) {
      const preview = schema.data[0];
      return JSON.stringify(preview, null, 2).slice(0, 300);
    }
    // Otherwise show the whole schema, truncated
    const s = JSON.stringify(schema, null, 2);
    return s.length > 300 ? s.slice(0, 300) + '\n  ...' : s;
  } catch {
    return '{}';
  }
}

export function EndpointCard({ endpoint }: { endpoint: APIEndpoint }) {
  const preview = formatResponsePreview(endpoint.response_schema);
  return (
    <article className="spec-card">
      <div className="spec-card__header">
        <span className={`method method--${endpoint.method.toLowerCase()}`}>{endpoint.method}</span>
        <code>{endpoint.path}</code>
      </div>
      <p>{endpoint.description}</p>
      <div className="endpoint-response-preview">
        <span className="eyebrow" style={{ fontSize: '0.65rem' }}>Response Example</span>
        <pre className="response-pre">{preview}</pre>
      </div>
    </article>
  );
}

// ---------------------------------------------------------------------------
// Relationship card
// ---------------------------------------------------------------------------
export function RelationshipCard({ relationship }: { relationship: Relationship }) {
  return (
    <article className="spec-card spec-card--compact">
      <div className="spec-card__header">
        <span className="status-pill">{relationship.relation_type}</span>
        <code>{relationship.source_table}.{relationship.source_field}</code>
      </div>
      <p>
        References <strong>{relationship.target_table}</strong>
      </p>
    </article>
  );
}

// ---------------------------------------------------------------------------
// Access rule card
// ---------------------------------------------------------------------------
export function AccessRuleCard({ rule }: { rule: AccessRule }) {
  return (
    <article className="spec-card spec-card--compact">
      <div className="spec-card__header">
        <span className="status-pill status-pill--accent">{rule.role}</span>
        <code>{toTitleCase(rule.resource)}</code>
      </div>
      <p>{formatList(rule.actions)}</p>
    </article>
  );
}

// ---------------------------------------------------------------------------
// Workflow card
// ---------------------------------------------------------------------------
export function WorkflowCard({ workflow }: { workflow: DomainWorkflow }) {
  return (
    <article className="table-card">
      <div className="table-card__header">
        <h4>{workflow.name}</h4>
        <span>{workflow.steps.length} steps</span>
      </div>
      <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '0.75rem' }}>
        {workflow.description}
      </p>
      <div className="field-list">
        {workflow.steps.map((step) => (
          <div className="field-pill" key={step.step}>
            <strong>{step.step}. {step.name}</strong>
            <span className="status-pill status-pill--accent" style={{ fontSize: '0.65rem' }}>{step.actor}</span>
            <small style={{ display: 'block', marginTop: '0.25rem' }}>{step.description}</small>
          </div>
        ))}
      </div>
    </article>
  );
}

// ---------------------------------------------------------------------------
// Validation card
// ---------------------------------------------------------------------------
export function ValidationCard({ validation }: { validation: ValidationResult }) {
  const issueGroups = [
    { title: 'Errors', items: validation.issues.filter((issue) => issue.severity === 'error') },
    { title: 'Warnings', items: validation.warnings.filter((issue) => issue.severity === 'warning') },
    { title: 'Info', items: [...validation.issues, ...validation.warnings].filter((issue) => issue.severity === 'info') },
  ];

  return (
    <div className="validation-stack">
      <div className="validation-summary">
        <div>
          <span>Passed</span>
          <strong>{formatBoolean(validation.validation_passed)}</strong>
        </div>
        <div>
          <span>Issues</span>
          <strong>{validation.issues_found ?? validation.issues.length}</strong>
        </div>
        <div>
          <span>Warnings</span>
          <strong>{validation.warnings_found ?? validation.warnings.length}</strong>
        </div>
        <div>
          <span>Auto-fixes</span>
          <strong>{validation.auto_fixes_applied ?? validation.auto_fixes.length}</strong>
        </div>
      </div>

      {validation.auto_fixes.length > 0 ? (
        <div className="fix-list">
          {validation.auto_fixes.map((fix) => (
            <div className="fix-chip" key={fix}>
              {fix}
            </div>
          ))}
        </div>
      ) : null}

      <div className="issue-groups">
        {issueGroups.map((group) => (
          <div key={group.title} className="issue-group">
            <h4>{group.title}</h4>
            {group.items.length > 0 ? (
              group.items.map((issue) => (
                <article className="issue-card" key={issue.id}>
                  <div className="issue-card__header">
                    <span className={`severity severity--${issue.severity}`}>{issue.severity}</span>
                    {issue.location ? <code>{issue.location}</code> : null}
                  </div>
                  <p>{issue.message}</p>
                  {issue.suggestion ? <small>Suggestion: {issue.suggestion}</small> : null}
                </article>
              ))
            ) : (
              <div className="empty-state">No {group.title.toLowerCase()} reported.</div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
