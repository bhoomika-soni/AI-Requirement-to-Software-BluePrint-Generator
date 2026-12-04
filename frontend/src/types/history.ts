import type { FinalAppConfig, ValidationResult } from './compiler';

export interface Project {
  id: number;
  project_name: string;
  original_requirement: string;
  created_at: string;
  updated_at: string;
  blueprint_count: number;
}

export interface BlueprintSummary {
  id: number;
  project_id: number;
  project_name: string;
  original_requirement: string;
  spec_id: string;
  app_name: string;
  consistency_score: number;
  validation_passed: boolean;
  created_at: string;
}

export interface BlueprintDetail extends BlueprintSummary {
  generated_content: FinalAppConfig;
  validation_report: ValidationResult;
}

export interface Page<T> {
  items: T[];
  total: number;
}
