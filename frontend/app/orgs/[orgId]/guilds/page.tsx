"use client";

import { useEffect, useMemo, useState } from "react";

import { apiGet, apiPost } from "@/lib/backend";

type Guild = {
  id: string;
  name: string;
  icon?: string | null;
  owner?: boolean | null;
  permissions?: string | null;
};

type ConnectedGuild = {
  id: string;
  organisation_id: string;
  guild_id: string;
  guild_name?: string | null;
  created_at: string;
  updated_at: string;
};

export default function OrgGuildsPage({ params }: { params: { orgId: string } }) {
  const orgId = params.orgId;
  const [meGuilds, setMeGuilds] = useState<Guild[]>([]);
  const [connected, setConnected] = useState<ConnectedGuild[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const connect = async (guildId: string) => {
    setError(null);
    setLoading(true);
    try {
      const created = await apiPost<ConnectedGuild>(`/orgs/${orgId}/discord/guilds/from-oauth`, {
        guild_id: guildId
      });
      setConnected([created, ...connected.filter((c) => c.id !== created.id)]);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  };

  const load = async () => {
    setError(null);
    setLoading(true);
    try {
      const [g, c] = await Promise.all([
        apiGet<Guild[]>("/me/guilds"),
        apiGet<ConnectedGuild[]>(`/orgs/${orgId}/discord/guilds`)
      ]);
      setMeGuilds(g);
      setConnected(c);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  };

  const connectedGuildIds = useMemo(() => new Set(connected.map((c) => String(c.guild_id))), [connected]);

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [orgId]);

  return (
    <div>
      <div className="row" style={{ justifyContent: "space-between" }}>
        <div>
          <h1 style={{ margin: 0 }}>Guilds</h1>
          <div className="muted" style={{ marginTop: 6 }}>
            These are guilds from your Discord OAuth session (<code>/me/guilds</code>). Click “Connect” to link one to
            this org.
          </div>
        </div>
        <div className="row">
          <button onClick={load} disabled={loading}>
            Refresh
          </button>
        </div>
      </div>

      {error ? <pre style={{ marginTop: 12 }}>{error}</pre> : null}

      <div className="grid" style={{ marginTop: 12 }}>
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Available (OAuth)</h3>
          {meGuilds.length === 0 ? (
            <p className="muted">No guilds returned. Try logging in again.</p>
          ) : (
            meGuilds.map((g) => (
              <div key={g.id} style={{ padding: "10px 0", borderTop: "1px solid rgba(255,255,255,0.08)" }}>
                <div style={{ fontWeight: 650 }}>{g.name}</div>
                <div className="muted" style={{ fontSize: 12 }}>
                  {g.id}
                </div>
                <div className="row" style={{ marginTop: 8 }}>
                  {connectedGuildIds.has(g.id) ? (
                    <span className="muted">Connected</span>
                  ) : (
                    <button className="primary" onClick={() => connect(g.id)} disabled={loading}>
                      Connect
                    </button>
                  )}
                </div>
              </div>
            ))
          )}
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>Connected (Org)</h3>
          {connected.length === 0 ? (
            <p className="muted">No connected guilds yet.</p>
          ) : (
            connected.map((c) => (
              <div key={c.id} style={{ padding: "10px 0", borderTop: "1px solid rgba(255,255,255,0.08)" }}>
                <div style={{ fontWeight: 650 }}>{c.guild_name ?? "Unknown guild"}</div>
                <div className="muted" style={{ fontSize: 12 }}>
                  {c.guild_id} • mapping id: {c.id}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
