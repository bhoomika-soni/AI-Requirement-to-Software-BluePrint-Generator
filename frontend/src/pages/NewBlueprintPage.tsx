import { useState } from 'react';

import { FormField } from '@/components/auth/FormField';
import { BlueprintResult } from '@/components/blueprint/BlueprintResult';
import { ErrorBanner } from '@/components/ErrorBanner';
import { LoadingState } from '@/components/LoadingState';
import { PromptInput } from '@/components/PromptInput';
import { useCompiler } from '@/hooks/useCompiler';
import { Link } from '@/router/router';

export default function NewBlueprintPage() {
  const {
    prompt, setPrompt, projectName, setProjectName, data, submittedPrompt, savedId,
    loading, error, submit, reset,
  } = useCompiler();
  const [nameError, setNameError] = useState<string>();

  const handleGenerate = () => {
    if (!projectName.trim()) {
      setNameError('Enter a project name.');
      return;
    }
    setNameError(undefined);
    void submit();
  };

  const handleReset = () => {
    setNameError(undefined);
    reset();
  };

  return (
    <>
      <header className="page-header">
        <p className="eyebrow">New blueprint</p>
        <h1>Describe your application</h1>
        <p>Each blueprint you generate here is saved to your history.</p>
      </header>

      <div className="generator">
        <section className="panel">
          <FormField
            label="Project name"
            type="text"
            value={projectName}
            onChange={setProjectName}
            autoComplete="off"
            error={nameError}
            maxLength={200}
          />
        </section>
        <PromptInput
          value={prompt}
          onChange={setPrompt}
          onGenerate={handleGenerate}
          onReset={handleReset}
          disabled={loading}
        />
        {error ? <ErrorBanner message={error} /> : null}
        {loading ? <LoadingState /> : null}
        {!loading && data ? (
          <>
            {savedId ? (
              <p className="success-note" role="status">
                Saved to your history. <Link to={`/history/${savedId}`}>Open saved blueprint</Link>
              </p>
            ) : (
              <p className="notice" role="status">The server did not confirm that this result was saved.</p>
            )}
            <BlueprintResult key={data.spec_id} blueprint={data} requirement={submittedPrompt} />
          </>
        ) : null}
      </div>
    </>
  );
}
