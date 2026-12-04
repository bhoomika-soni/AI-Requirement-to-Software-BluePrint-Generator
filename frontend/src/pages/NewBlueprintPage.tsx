import { ErrorBanner } from '@/components/ErrorBanner';
import { LoadingState } from '@/components/LoadingState';
import { PromptInput } from '@/components/PromptInput';
import { ResultSectionView } from '@/components/ResultSection';
import { ScoreMeter } from '@/components/ScoreMeter';
import { useCompiler } from '@/hooks/useCompiler';
import { API_BASE } from '@/services/apiClient';

function ExportButtons({ specId }: { specId: string }) {
  const handleExportJson = () => {
    window.open(`${API_BASE}/export/json/${specId}`, '_blank');
  };

  const handleExportMarkdown = () => {
    window.open(`${API_BASE}/export/markdown/${specId}`, '_blank');
  };

  const handleExportPdf = () => {
    window.print();
  };

  return (
    <div className="export-buttons">
      <p className="eyebrow" style={{ marginBottom: '0.5rem' }}>Export Blueprint</p>
      <div className="export-button-row">
        <button className="button button--ghost" type="button" onClick={handleExportJson} title="Download JSON blueprint">
          ⬇ JSON
        </button>
        <button className="button button--ghost" type="button" onClick={handleExportMarkdown} title="Download Markdown blueprint">
          📄 Markdown
        </button>
        <button className="button button--ghost" type="button" onClick={handleExportPdf} title="Print / Save as PDF">
          🖨 PDF
        </button>
      </div>
    </div>
  );
}

function EmptyState() {
  return (
    <section className="panel empty-dashboard">
      <div className="empty-dashboard__icon">⚙️</div>
      <p className="eyebrow">Ready</p>
      <h3>Your blueprint will appear here</h3>
      <p>
        Describe an application idea and AppForge AI will generate a complete software blueprint — including intent,
        schema, APIs, relationships, access rules, workflows, and validation.
      </p>
      <p className="empty-dashboard__hint">
        Pick a template from the prompt gallery or write your own description.
      </p>
    </section>
  );
}

export default function NewBlueprintPage() {
  const { prompt, setPrompt, data, loading, error, submit, reset, canSubmit } = useCompiler();

  const consistencyScore = data?.validation.consistency_score ?? 0;
  const scoreBreakdown = data?.validation.score_breakdown;

  return (
    <>
      <header className="page-header">
        <p className="eyebrow">New blueprint</p>
        <h1>Describe your application</h1>
        <p>Each blueprint you generate here is saved to your account.</p>
      </header>

      <section className="content-grid">
        <div className="left-column">
          <PromptInput
            value={prompt}
            onChange={setPrompt}
            onGenerate={submit}
            onReset={reset}
            disabled={!canSubmit}
          />
          <ScoreMeter score={consistencyScore} breakdown={scoreBreakdown} />
          {data?.spec_id && <ExportButtons specId={data.spec_id} />}
          {error ? <ErrorBanner message={error} /> : null}
        </div>

        <div className="right-column">
          {loading ? (
            <LoadingState />
          ) : data ? (
            <ResultSectionView
              intent={data.intent}
              validation={data.validation}
              tables={data.design.db_tables}
              endpoints={data.design.api_endpoints}
              relationships={data.design.relationships}
              accessRules={data.design.access_rules}
              workflows={data.design.workflows ?? []}
              appType={data.intent.app_type}
              generatedAt={data.generated_at}
            />
          ) : (
            <EmptyState />
          )}
        </div>
      </section>
    </>
  );
}
