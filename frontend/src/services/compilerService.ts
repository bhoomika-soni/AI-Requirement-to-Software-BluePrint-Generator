import { apiRequest, ApiError } from './apiClient';
import type { CompileRequest, CompileResponse } from '@/types/compiler';

// Existing code imports this name.
export { ApiError as CompilerApiError };

export interface CompileResult {
  blueprint: CompileResponse;
  /** The saved blueprint's id, from the response headers. */
  savedId: number | null;
}

export async function compileApplication(request: CompileRequest): Promise<CompileResult> {
  // When logged in, the backend also saves the result to the user's history.
  let savedId: number | null = null;
  const blueprint = await apiRequest<CompileResponse>('/compile/full', {
    method: 'POST',
    body: request,
    timeoutMs: 90000,
    onResponse: (response) => {
      savedId = Number(response.headers.get('X-Blueprint-Id')) || null;
    },
  });
  return { blueprint, savedId };
}
