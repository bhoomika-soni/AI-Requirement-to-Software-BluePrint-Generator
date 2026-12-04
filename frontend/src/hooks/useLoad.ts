import { useCallback, useEffect, useState } from 'react';

/** Load data when *key* changes. Late responses for an old key are ignored. */
export function useLoad<T>(load: () => Promise<T>, key: string) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let current = true;
    setLoading(true);
    setError(null);
    load()
      .then((result) => {
        if (current) setData(result);
      })
      .catch((caught: unknown) => {
        if (!current) return;
        setData(null);
        setError(caught instanceof Error ? caught.message : 'Could not load this page.');
      })
      .finally(() => {
        if (current) setLoading(false);
      });
    return () => {
      current = false;
    };
    // `load` is recreated on every render; `key` describes what it fetches.
  }, [key, version]);

  const reload = useCallback(() => setVersion((value) => value + 1), []);

  return { data, error, loading, reload };
}
