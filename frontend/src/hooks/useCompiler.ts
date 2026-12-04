import { useCallback, useMemo, useState } from 'react';

import { compileApplication, CompilerApiError } from '../services/compilerService';
import type { CompileResponse } from '@/types/compiler';

const DEFAULT_PROMPT =
  'Build a task management app for teams with roles, projects, tasks, comments, deadlines, and notifications.';

export interface UseCompilerState {
  prompt: string;
  setPrompt: (value: string) => void;
  projectName: string;
  setProjectName: (value: string) => void;
  /** The requirement that produced the current result. */
  submittedPrompt: string;
  savedId: number | null;

  // names expected by DashboardPage
  data: CompileResponse | null;
  submit: () => Promise<void>;
  reset: () => void;

  loading: boolean;
  error: string | null;
  errorDetails: unknown;
  lastUpdatedAt: string | null;
  isEmpty: boolean;
  canSubmit: boolean;
}

export function useCompiler(): UseCompilerState {
  const [prompt, setPrompt] = useState(DEFAULT_PROMPT);
  const [projectName, setProjectName] = useState('');
  const [submittedPrompt, setSubmittedPrompt] = useState('');
  const [savedId, setSavedId] = useState<number | null>(null);
  const [result, setResult] = useState<CompileResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [errorDetails, setErrorDetails] = useState<unknown>(null);
  const [lastUpdatedAt, setLastUpdatedAt] = useState<string | null>(null);

  const canSubmit = useMemo(
    () => prompt.trim().length > 0 && !loading,
    [prompt, loading]
  );

  const runCompilation = useCallback(async () => {
    if (!prompt.trim()) {
      setError('Please enter an application description before generating.');
      return;
    }

    setLoading(true);
    setError(null);
    setErrorDetails(null);

    try {
      const requirement = prompt.trim();
      const { blueprint, savedId: id } = await compileApplication({
        prompt: requirement,
        project_name: projectName.trim() || undefined,
      });

      setResult(blueprint);
      setSubmittedPrompt(requirement);
      setSavedId(id);
      setLastUpdatedAt(new Date().toISOString());
    } catch (err) {
      if (err instanceof CompilerApiError) {
        setError(err.message);
        setErrorDetails(err.details);
      } else if (err instanceof Error) {
        setError(err.message);
      } else {
        setError(
          'Unexpected error while compiling application specification.'
        );
      }
    } finally {
      setLoading(false);
    }
  }, [prompt, projectName]);

  const reset = useCallback(() => {
    setPrompt(DEFAULT_PROMPT);
    setProjectName('');
    setSubmittedPrompt('');
    setSavedId(null);
    setResult(null);
    setError(null);
    setErrorDetails(null);
    setLastUpdatedAt(null);
  }, []);

  return {
    prompt,
    setPrompt,
    projectName,
    setProjectName,
    submittedPrompt,
    savedId,

    // aliases expected by DashboardPage
    data: result,
    submit: runCompilation,
    reset,

    loading,
    error,
    errorDetails,
    lastUpdatedAt,

    isEmpty: result === null,
    canSubmit,
  };
}