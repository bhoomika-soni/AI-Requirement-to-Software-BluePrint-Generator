import { apiRequest, ApiError } from './apiClient';
import type { BlueprintDetail, BlueprintSummary, Page, Project } from '@/types/history';

interface ListOptions {
  search?: string;
  limit?: number;
  offset?: number;
}

function toQuery({ search = '', limit = 20, offset = 0 }: ListOptions): string {
  return new URLSearchParams({ search, limit: String(limit), offset: String(offset) }).toString();
}

export const fetchProjects = (options: ListOptions = {}) =>
  apiRequest<Page<Project>>(`/projects?${toQuery(options)}`);

export const fetchBlueprints = (options: ListOptions = {}) =>
  apiRequest<Page<BlueprintSummary>>(`/blueprints?${toQuery(options)}`);

export const fetchBlueprint = (id: number) => apiRequest<BlueprintDetail>(`/blueprints/${id}`);

/** Delete a blueprint, and its project too if nothing else is left in it. */
export async function deleteBlueprint(blueprint: BlueprintSummary): Promise<void> {
  await apiRequest<void>(`/blueprints/${blueprint.id}`, { method: 'DELETE' });
  try {
    const project = await apiRequest<Project>(`/projects/${blueprint.project_id}`);
    if (project.blueprint_count === 0) {
      await apiRequest<void>(`/projects/${project.id}`, { method: 'DELETE' });
    }
  } catch (error) {
    // The blueprint is already deleted; a leftover empty project is harmless.
    if (!(error instanceof ApiError)) throw error;
  }
}
