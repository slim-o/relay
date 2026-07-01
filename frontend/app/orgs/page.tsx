"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { apiGet, apiPost } from "@/lib/backend";

type Me = {
  id: string;
  discord_user_id: number;
  username: string;
  global_name?: string | null;
};

type Org = {
  id: string;
  name: string;
  created_at: string;
  updated_at: string;
};

export default function OrgsPage() {
  const [me, setMe] = useState<Me | null>(null);
  const [orgs, setOrgs] = useState<Org[]>([]);
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function load() {
    setError(null);
    setLoading(true);
    try {
      const user = await apiGet<Me>("/me");
      setMe(user);
      const data = await apiGet<Org[]>("/orgs");
      setOrgs(data);
    } catch (e) {
      setMe(null);
      setOrgs([]);
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  async function createOrg() {
    setError(null);
    setLoading(true);
    try {
      const created = await apiPost<Org>("/orgs", { name });
      setName("");
      setOrgs([created, ...orgs]);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="container">
      <div className="card">
        <div className="row" style={{ justifyContent: "space-between" }}>
          <h1 style={{ margin: 0 }}>Organisations</h1>
          <Link href="/">Home</Link>
        </div>

        <p className="muted">
          An org is a tenant/account in Relay. This page now lists only the orgs you belong to (Discord OAuth user).
        </p>

        {me ? (
          <div className="muted" style={{ fontSize: 12 }}>
            Signed in as {me.global_name ?? me.username} (user_id: {me.id})
          </div>
        ) : (
          <div className="muted" style={{ fontSize: 12 }}>
            Not signed in. Go to <Link href="/">Home</Link> and click “Sign in with Discord”.
          </div>
        )}

        <div className="row">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Org name (e.g. My Community)"
            style={{ minWidth: 320 }}
          />
          <button className="primary" onClick={createOrg} disabled={!me || !name || loading}>
            Create org
          </button>
          <button onClick={load} disabled={loading}>
            Refresh
          </button>
        </div>

        {error ? <pre style={{ marginTop: 12 }}>{error}</pre> : null}

        <div style={{ marginTop: 12 }}>
          {orgs.length === 0 ? (
            <p className="muted">No orgs yet.</p>
          ) : (
            <div className="grid">
              {orgs.map((org) => (
                <div className="card" key={org.id}>
                  <div style={{ fontWeight: 650 }}>{org.name}</div>
                  <div className="muted" style={{ fontSize: 12 }}>
                    {org.id}
                  </div>
                  <div className="row" style={{ marginTop: 10 }}>
                    <Link href={`/orgs/${org.id}/guilds`}>Guilds</Link>
                    <Link href={`/orgs/${org.id}/products`}>Products</Link>
                    <Link href={`/orgs/${org.id}/providers/paypal`}>PayPal</Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
