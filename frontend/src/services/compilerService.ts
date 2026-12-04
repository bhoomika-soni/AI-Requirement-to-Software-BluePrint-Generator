import { apiRequest, ApiError } from './apiClient';
import type { CompileRequest, CompileResponse } from '@/types/compiler';

// Existing code imports this name.
export { ApiError as CompilerApiError };

export function compileApplication(request: CompileRequest): Promise<CompileResponse> {
  // When logged in, the backend also saves the result to the user's history.
  return apiRequest<CompileResponse>('/compile/full', {
    method: 'POST',
    body: request,
    timeoutMs: 90000,
  });
}
