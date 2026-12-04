import { API_BASE } from '@/services/apiClient';

export function ExportButtons({ specId }: { specId: string }) {
  const open = (format: 'json' | 'markdown') =>
    window.open(`${API_BASE}/export/${format}/${encodeURIComponent(specId)}`, '_blank');

  return (
    <div className="export-button-row" aria-label="Export blueprint">
      <button className="button button--ghost" type="button" onClick={() => open('json')}>
        ⬇ JSON
      </button>
      <button className="button button--ghost" type="button" onClick={() => open('markdown')}>
        📄 Markdown
      </button>
      <button className="button button--ghost" type="button" onClick={() => window.print()}>
        🖨 PDF
      </button>
    </div>
  );
}
