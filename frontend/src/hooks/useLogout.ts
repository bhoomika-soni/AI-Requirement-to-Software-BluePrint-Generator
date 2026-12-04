import { useState } from 'react';

import { useAuth } from '@/context/AuthContext';
import { useRouter } from '@/router/router';

export function useLogout() {
  const { logout } = useAuth();
  const { navigate } = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleLogout = async () => {
    setBusy(true);
    setError(null);
    try {
      await logout();
      navigate('/login', { replace: true });
    } catch (caught) {
      // Stay logged in on screen if the server did not confirm the logout.
      setError(caught instanceof Error ? caught.message : 'Logout failed.');
      setBusy(false);
    }
  };

  return { handleLogout, busy, error };
}
