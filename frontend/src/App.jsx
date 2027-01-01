import { useEffect, useState } from "react";

export default function App() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    fetch("/api/health")
      .then((res) => res.json())
      .then(setHealth)
      .catch(() => setError(true));
  }, []);

  return (
    <main style={{ fontFamily: "sans-serif", padding: "2rem" }}>
      <h1>TestSmith</h1>
      {error && <p>Backend: unreachable</p>}
      {!error && !health && <p>Checking backend...</p>}
      {health && (
        <>
          <p>Backend: {health.status}</p>
          <p>Database: {health.database}</p>
        </>
      )}
    </main>
  );
}
