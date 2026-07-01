"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { apiGet, apiPost, BACKEND_URL } from "@/lib/backend";

type Me = {
  id: string;
  discord_user_id: number;
  username: string;
  global_name?: string | null;
  avatar?: string | null;
};

export default function HomePage() {
  const [me, setMe] = useState<Me | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const loginUrl = useMemo(() => `${BACKEND_URL}/auth/discord/login`, []);

  async function refreshMe() {
    setError(null);
    setLoading(true);
    try {
      const data = await apiGet<Me>("/me");
      setMe(data);
    } catch (e) {
      setMe(null);
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  async function logout() {
    setError(null);
    try {
      await apiPost("/auth/logout");
      await refreshMe();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }

  useEffect(() => {
    refreshMe();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="container">
      <div className="grid">
        <div className="card">
          <h1 style={{ marginTop: 0 }}>Relay</h1>
          <p className="muted" style={{ marginTop: 0 }}>
            Minimal dashboard (API-first) for Discord OAuth + guild/product setup.
          </p>

          <div className="row">
            <a href={loginUrl}>
              <button className="primary">Sign in with Discord</button>
            </a>
            <button className="danger" onClick={logout} disabled={!me}>
              Logout
            </button>
            <button onClick={refreshMe} disabled={loading}>
              Refresh
            </button>
            <Link href="/orgs">Go to Orgs</Link>
            <Link href="/account">My Account</Link>
          </div>

          <div style={{ marginTop: 12 }}>
            {me ? (
              <pre>{JSON.stringify(me, null, 2)}</pre>
            ) : (
              <p className="muted">Not logged in (or session cookie not set).</p>
            )}
            {error ? <pre>{error}</pre> : null}
          </div>
        </div>

        <div className="card">
          <h2 style={{ marginTop: 0 }}>Dev Notes</h2>
          <ul className="muted">
            <li>
              Use the same host for backend + frontend (recommend{" "}
              <code>127.0.0.1</code>) so cookies behave predictably.
            </li>
            <li>
              Backend must allow CORS from <code>http://127.0.0.1:3000</code>.
            </li>
          </ul>
        </div>
      </div>
    </div>
  );
}
