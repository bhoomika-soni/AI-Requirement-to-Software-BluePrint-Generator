import { Brand } from '@/components/Brand';
import { useAuth } from '@/context/AuthContext';
import { Link } from '@/router/router';

const FEATURES = [
  { title: 'Database schema', text: 'Tables, typed fields and the relationships between them.' },
  { title: 'API endpoints', text: 'CRUD routes plus business actions suited to your domain.' },
  { title: 'Roles and workflows', text: 'Who can do what, and the steps each person follows.' },
  { title: 'Architecture advice', text: 'Suggested stack, deployment and non-functional requirements.' },
  { title: 'Validation report', text: 'A consistency score with the issues and warnings found.' },
  { title: 'History and export', text: 'Blueprints saved to your account, exportable as JSON or Markdown.' },
];

const STEPS = [
  { title: 'Intent extraction', text: 'Finds the domain, features and users in your description.' },
  { title: 'Design generation', text: 'Drafts tables, APIs, screens and access rules.' },
  { title: 'Schema enrichment', text: 'Adds field types and example responses.' },
  { title: 'Validation and repair', text: 'Checks that the parts of the design agree.' },
  { title: 'Final assembly', text: 'Packages everything into one blueprint.' },
];

export default function LandingPage() {
  const { status } = useAuth();
  const loggedIn = status === 'authenticated';

  return (
    <div className="landing">
      <header className="landing__nav">
        <Brand />
        <nav aria-label="Account">
          {loggedIn ? (
            <Link to="/dashboard" className="button button--primary">Open dashboard</Link>
          ) : (
            <>
              <Link to="/login" className="button button--ghost">Log in</Link>
              <Link to="/register" className="button button--primary">Sign up</Link>
            </>
          )}
        </nav>
      </header>

      <main>
        <section className="landing__hero">
          <p className="eyebrow">Requirement to software blueprint</p>
          <h1>Turn an app idea into a plan you can build from</h1>
          <p>
            Describe your application in plain English. AppForge AI produces a structured blueprint with data design,
            APIs, roles, workflows and a validation report.
          </p>
          <div className="landing__actions">
            <Link to={loggedIn ? '/new' : '/register'} className="button button--primary">
              {loggedIn ? 'New blueprint' : 'Get started'}
            </Link>
            <a href="#how-it-works" className="button button--ghost">How it works</a>
          </div>
        </section>

        <section className="landing__section" aria-labelledby="features-title">
          <h2 id="features-title">What you get</h2>
          <div className="feature-grid">
            {FEATURES.map((feature) => (
              <article className="panel feature-card" key={feature.title}>
                <h3>{feature.title}</h3>
                <p>{feature.text}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="landing__section" id="how-it-works" aria-labelledby="how-title">
          <h2 id="how-title">How it works</h2>
          <ol className="step-list">
            {STEPS.map((step, index) => (
              <li className="panel" key={step.title}>
                <span className="step-list__number" aria-hidden="true">{index + 1}</span>
                <h3>{step.title}</h3>
                <p>{step.text}</p>
              </li>
            ))}
          </ol>
        </section>
      </main>

      <footer className="landing__footer">AppForge AI</footer>
    </div>
  );
}
