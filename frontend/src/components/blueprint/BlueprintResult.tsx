import { useState } from 'react';
import type { KeyboardEvent, ReactNode } from 'react';

import { ExportButtons } from './ExportButtons';
import {
  AccessRuleCard,
  EndpointCard,
  JsonTable,
  RecordList,
  RelationshipCard,
  Section,
  TableCard,
  ValidationCard,
  WorkflowCard,
} from '@/components/ResultSection';
import { ScoreMeter } from '@/components/ScoreMeter';
import type { APIEndpoint, FinalAppConfig } from '@/types/compiler';
import { formatDate } from '@/utils/dates';
import { formatBoolean, formatList, toTitleCase } from '@/utils/formatters';

const TABS = [
  'Overview',
  'Requirements',
  'User Roles',
  'Modules',
  'Database Schema',
  'API Endpoints',
  'Architecture',
  'Workflows',
  'Validation Report',
] as const;

type Tab = (typeof TABS)[number];

function Empty({ text }: { text: string }) {
  return <div className="empty-state">{text}</div>;
}

function labelled(record: Record<string, string>) {
  return Object.entries(record).map(([key, value]) => ({ label: toTitleCase(key), value }));
}

interface BlueprintResultProps {
  blueprint: FinalAppConfig;
  requirement: string;
}

export function BlueprintResult({ blueprint, requirement }: BlueprintResultProps) {
  const [active, setActive] = useState<Tab>('Overview');
  const { intent, design, validation } = blueprint;
  const workflows = design.workflows ?? [];
  const relationships = design.relationships ?? [];
  const accessRules = design.access_rules ?? [];
  const nfrs = Object.entries(intent.non_functional_requirements ?? {}).filter(([, items]) => items.length > 0);
  const roles = Array.from(new Set([...(intent.user_roles ?? []), ...accessRules.map((rule) => rule.role)]));

  // Plain create/read/update/delete routes of a table; everything else is a business action.
  const crudPaths = new Set(design.db_tables.flatMap((table) => [`/api/${table.name}`, `/api/${table.name}/{id}`]));
  const crud = design.api_endpoints.filter((endpoint) => crudPaths.has(endpoint.path));
  const business = design.api_endpoints.filter((endpoint) => !crudPaths.has(endpoint.path));

  const endpointSection = (title: string, endpoints: APIEndpoint[]) =>
    endpoints.length > 0 ? (
      <Section title={title} subtitle={`${endpoints.length} routes`}>
        {endpoints.map((endpoint) => (
          <EndpointCard key={`${endpoint.method}:${endpoint.path}`} endpoint={endpoint} />
        ))}
      </Section>
    ) : null;

  const panels: Record<Tab, ReactNode> = {
    Overview: (
      <>
        <Section title={intent.app_name} subtitle={toTitleCase(intent.app_type)}>
          <JsonTable
            rows={[
              { label: 'Target Users', value: intent.target_users },
              { label: 'Auth Required', value: formatBoolean(intent.auth_required) },
              { label: 'Generated', value: formatDate(blueprint.generated_at) },
              { label: 'Tables', value: String(design.db_tables.length) },
              { label: 'API Endpoints', value: String(design.api_endpoints.length) },
              { label: 'Workflows', value: String(workflows.length) },
            ]}
          />
        </Section>
        <ScoreMeter score={validation.consistency_score} breakdown={validation.score_breakdown} />
      </>
    ),
    Requirements: (
      <>
        <Section title="Original requirement">
          <p className="requirement-text">{requirement}</p>
        </Section>
        <Section title="Core features">
          <RecordList items={intent.core_features} />
        </Section>
        <Section title="Non-functional requirements">
          {nfrs.length === 0 ? <Empty text="None listed." /> : null}
          {nfrs.map(([category, items]) => (
            <div key={category} className="nfr-category">
              <span className="nfr-category__label">{toTitleCase(category)}</span>
              <RecordList items={items} />
            </div>
          ))}
        </Section>
      </>
    ),
    'User Roles': (
      <Section title="Roles and permissions" subtitle={`${roles.length} roles`}>
        {roles.length === 0 ? <Empty text="No roles defined." /> : null}
        {roles.map((role) => (
          <div key={role} className="role-group">
            <h4>{role}</h4>
            {accessRules.filter((rule) => rule.role === role).map((rule) => (
              <AccessRuleCard key={rule.resource} rule={rule} />
            ))}
          </div>
        ))}
      </Section>
    ),
    Modules: (
      <Section title="Application screens and modules" subtitle={`${design.ui_components.length} screens`}>
        {design.ui_components.length === 0 ? <Empty text="No screens defined." /> : null}
        {design.ui_components.map((component) => (
          <article className="spec-card" key={component.name}>
            <div className="spec-card__header">
              <span className="status-pill status-pill--accent">{component.type}</span>
              <code>{component.name}</code>
            </div>
            <p>Fields: {formatList(component.fields)}</p>
            <p>Actions: {formatList(component.actions)}</p>
          </article>
        ))}
      </Section>
    ),
    'Database Schema': (
      <>
        <Section title="Tables" subtitle={`${design.db_tables.length} tables`}>
          {design.db_tables.map((table) => <TableCard key={table.name} table={table} />)}
        </Section>
        <Section title="Relationships" subtitle={`${relationships.length} links`}>
          {relationships.length === 0 ? <Empty text="No relationships defined." /> : null}
          {relationships.map((item) => (
            <RelationshipCard key={`${item.source_table}.${item.source_field}`} relationship={item} />
          ))}
        </Section>
      </>
    ),
    'API Endpoints': (
      <>
        {design.api_endpoints.length === 0 ? <Empty text="No endpoints defined." /> : null}
        {endpointSection('CRUD endpoints', crud)}
        {endpointSection('Business endpoints', business)}
      </>
    ),
    Architecture: (
      <>
        <Section title="Recommended architecture" subtitle={`Auth: ${design.auth_strategy}`}>
          <JsonTable rows={labelled(intent.architecture_recommendations ?? {})} />
        </Section>
        <Section title="Deployment">
          <JsonTable rows={labelled(intent.deployment_recommendations ?? {})} />
        </Section>
      </>
    ),
    Workflows: (
      <Section title="Application workflows" subtitle={`${workflows.length} workflows`}>
        {workflows.length === 0 ? <Empty text="No workflows defined." /> : null}
        {workflows.map((workflow) => <WorkflowCard key={workflow.name} workflow={workflow} />)}
      </Section>
    ),
    'Validation Report': (
      <>
        <ScoreMeter score={validation.consistency_score} breakdown={validation.score_breakdown} />
        <Section title="Validation report" subtitle="Pipeline quality checks">
          <ValidationCard validation={validation} />
        </Section>
      </>
    ),
  };

  const handleKeys = (event: KeyboardEvent<HTMLDivElement>) => {
    const step = event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : 0;
    if (!step) return;
    event.preventDefault();
    const index = (TABS.indexOf(active) + step + TABS.length) % TABS.length;
    setActive(TABS[index]);
    event.currentTarget.querySelectorAll('button')[index]?.focus();
  };

  return (
    <div className="blueprint-result">
      <ExportButtons specId={blueprint.spec_id} />
      <div className="tabs" role="tablist" aria-label="Blueprint sections" onKeyDown={handleKeys}>
        {TABS.map((tab, index) => (
          <button
            key={tab}
            type="button"
            role="tab"
            id={`tab-${index}`}
            aria-controls={`panel-${index}`}
            aria-selected={active === tab}
            tabIndex={active === tab ? 0 : -1}
            className="tabs__tab"
            onClick={() => setActive(tab)}
          >
            {tab}
          </button>
        ))}
      </div>
      {/* All panels stay in the page so that printing includes every section. */}
      {TABS.map((tab, index) => (
        <div
          key={tab}
          role="tabpanel"
          id={`panel-${index}`}
          aria-labelledby={`tab-${index}`}
          className="tab-panel results-grid"
          hidden={active !== tab}
        >
          {panels[tab]}
        </div>
      ))}
    </div>
  );
}
