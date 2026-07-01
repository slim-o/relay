"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { apiGet, apiPost, BACKEND_URL } from "@/lib/backend";

type Me = {
  id: string;
  discord_user_id: number;
  username: string;
  global_name?: string | null;
};

type Sub = {
  session_id: string;
  organisation_id: string;
  organisation_name: string;
  product_id: string;
  product_name: string;
  guild_id: string;
  guild_name?: string | null;
  status: string;
  paypal_subscription_id?: string | null;
  created_at: string;
  updated_at: string;
};

export default function AccountPage() {
  const [me, setMe] = useState<Me | null>(null);
  const [subs, setSubs] = useState<Sub[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const loginUrl = useMemo(() => {
    const next = encodeURIComponent("http://127.0.0.1:3000/account");
    return `${BACKEND_URL}/auth/discord/login?next=${next}`;
  }, []);

  async function load() {
    setError(null);
    setLoading(true);
    try {
      const user = await apiGet<Me>("/me");
      setMe(user);
      const s = await apiGet<Sub[]>("/me/subscriptions");
      setSubs(s);
    } catch (e) {
      setMe(null);
      setSubs([]);
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  async function cancel(sessionId: string) {
    setError(null);
    setLoading(true);
    try {
      await apiPost(`/me/subscriptions/${sessionId}/cancel`);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="container">
      <div className="card">
        <div className="row" style={{ justifyContent: "space-between" }}>
          <h1 style={{ margin: 0 }}>My Account</h1>
          <div className="row">
            <Link href="/">Home</Link>
            <Link href="/orgs">Admin</Link>
            <a href={loginUrl}>
              <button className="primary">Sign in</button>
            </a>
          </div>
        </div>

      <div style={{ marginTop: 10 }}>
        {me ? (
          <pre>{JSON.stringify(me, null, 2)}</pre>
        ) : (
          <p className="muted">Not signed in.</p>
        )}
        {error ? <pre>{error}</pre> : null}
      </div>

      <h2>Subscriptions</h2>
        {subs.length === 0 ? (
          <p className="muted">No subscriptions yet.</p>
        ) : (
          <div className="grid">
            {subs.map((s) => (
              <div className="card" key={s.session_id}>
                <div style={{ fontWeight: 650 }}>{s.product_name}</div>
                <div className="muted" style={{ fontSize: 12 }}>
                  {s.organisation_name}
                </div>
                <div className="muted" style={{ fontSize: 12, marginTop: 6 }}>
                  {s.guild_name ? `${s.guild_name} (${s.guild_id})` : s.guild_id}
                </div>
                <div className="row" style={{ marginTop: 10 }}>
                  <span className="muted">status: {s.status}</span>
                </div>
                <div className="muted" style={{ fontSize: 12, marginTop: 6 }}>
                  {s.paypal_subscription_id
                    ? `paypal_subscription_id: ${s.paypal_subscription_id}`
                    : "paypal_subscription_id: (missing)"}
                </div>
                <div className="row" style={{ marginTop: 10 }}>
                  <button className="danger" onClick={() => cancel(s.session_id)} disabled={loading || s.status === "cancelled"}>
                    Cancel
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
