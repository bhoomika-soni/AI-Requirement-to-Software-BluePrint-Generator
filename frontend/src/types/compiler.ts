// ============================================================
// AI Requirement-to-Software BluePrint Generator — TypeScript type definitions
// ============================================================

export interface CompileRequest {
  prompt: string;
  project_name?: string;
}

// ---------------------------------------------------------------------------
// Validation
// ---------------------------------------------------------------------------
export interface ValidationIssue {
  id: string;
  message: string;
  severity: 'error' | 'warning' | 'info';
  location?: string | null;
  suggestion?: string | null;
  details?: Record<string, unknown> | null;
}

export interface ScoreBreakdown {
  schema_completeness: number;
  relationship_integrity: number;
  api_coverage: number;
  auth_consistency: number;
  validation_quality: number;
}

export interface ValidationResult {
  validation_passed: boolean;
  issues: ValidationIssue[];
  warnings: ValidationIssue[];
  auto_fixes: string[];
  consistency_score: number;
  // New fields
  score_breakdown: ScoreBreakdown;
  issues_found: number;
  warnings_found: number;
  auto_fixes_applied: number;
}

// ---------------------------------------------------------------------------
// Intent
// ---------------------------------------------------------------------------
export interface IntentOutput {
  app_name: string;
  app_type: string;
  core_features: string[];
  target_users: string;
  auth_required: boolean;
  data_entities: string[];
  user_roles: string[];
  // New fields
  non_functional_requirements: Record<string, string[]>;
  architecture_recommendations: Record<string, string>;
  deployment_recommendations: Record<string, string>;
}

// ---------------------------------------------------------------------------
// Design
// ---------------------------------------------------------------------------
export interface UIComponent {
  name: string;
  type: string; // "page" | "form" | "list" | "card" | "modal"
  fields: string[];
  actions: string[];
}

export interface APIEndpoint {
  method: string; // "GET" | "POST" | "PUT" | "DELETE" | "PATCH"
  path: string;
  description: string;
  request_body?: Record<string, unknown> | null;
  response_schema: Record<string, unknown>;
}

export interface DBField {
  name: string;
  type: string;
  required: boolean;
  unique?: boolean;
}

export interface DBTable {
  name: string;
  fields: DBField[];
}

export interface Relationship {
  source_table: string;
  source_field: string;
  target_table: string;
  relation_type: string;
}

export interface AccessRule {
  role: string;
  resource: string;
  actions: string[];
}

export interface WorkflowStep {
  step: number;
  name: string;
  description: string;
  actor: string;
}

export interface DomainWorkflow {
  name: string;
  description: string;
  steps: WorkflowStep[];
}

export interface SystemDesignOutput {
  ui_components: UIComponent[];
  api_endpoints: APIEndpoint[];
  db_tables: DBTable[];
  relationships: Relationship[];
  access_rules: AccessRule[];
  auth_strategy: string;
  // New field
  workflows: DomainWorkflow[];
}

// ---------------------------------------------------------------------------
// Final assembled output
// ---------------------------------------------------------------------------
export interface FinalAppConfig {
  spec_id: string;
  intent: IntentOutput;
  design: SystemDesignOutput;
  validation: ValidationResult;
  generated_at: string;
}

export interface CompileResponse extends FinalAppConfig {}
