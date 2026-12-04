import { Link } from '@/router/router';

export function Brand({ to = '/' }: { to?: string }) {
  return (
    <Link to={to} className="brand">
      <span className="brand__mark" aria-hidden="true">AF</span>
      <span>AppForge AI</span>
    </Link>
  );
}
