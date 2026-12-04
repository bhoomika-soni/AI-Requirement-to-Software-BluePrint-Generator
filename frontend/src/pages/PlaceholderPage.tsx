interface PlaceholderPageProps {
  title: string;
  text: string;
}

export default function PlaceholderPage({ title, text }: PlaceholderPageProps) {
  return (
    <>
      <header className="page-header">
        <h1>{title}</h1>
      </header>
      <section className="panel placeholder">
        <h2>Coming in Phase 5</h2>
        <p>{text}</p>
      </section>
    </>
  );
}
