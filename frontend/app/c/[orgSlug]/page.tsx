"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { apiGet, BACKEND_URL } from "@/lib/backend";

type PublicOrg = { id: string; name: string; slug: string };
type PublicProduct = { id: string; name: string; slug: string };
type PublicGuild = { guild_id: string; guild_name?: string | null };

export default function PublicOrgBySlugPage({ params }: { params: { orgSlug: string } }) {
  const orgSlug = params.orgSlug;
  const [org, setOrg] = useState<PublicOrg | null>(null);
  const [products, setProducts] = useState<PublicProduct[]>([]);
  const [guilds, setGuilds] = useState<PublicGuild[]>([]);
  const [guildId, setGuildId] = useState<string | "">("");
  const [error, setError] = useState<string | null>(null);

  const loginUrl = useMemo(() => {
    const next = encodeURIComponent(`${window.location.origin}/c/${orgSlug}`);
    return `${BACKEND_URL}/auth/discord/login?next=${next}`;
  }, [orgSlug]);

  async function load() {
    setError(null);
    try {
      const [o, p, g] = await Promise.all([
        apiGet<PublicOrg>(`/public/c/${orgSlug}`),
        apiGet<PublicProduct[]>(`/public/c/${orgSlug}/products`),
        apiGet<PublicGuild[]>(`/public/c/${orgSlug}/guilds`)
      ]);
      setOrg(o);
      setProducts(p);
      setGuilds(g);
      if (!guildId && g.length === 1) setGuildId(g[0].guild_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [orgSlug]);

  return (
    <div className="container">
      <div className="card">
        <div className="row" style={{ justifyContent: "space-between" }}>
          <h1 style={{ margin: 0 }}>{org ? org.name : "Organisation"}</h1>
          <div className="row">
            <Link href="/account">My Account</Link>
            <a href={loginUrl}>
              <button className="primary">Sign in with Discord</button>
            </a>
          </div>
        </div>

      <p className="muted">
        Pick a server (guild) and subscribe to a product. Only published products are shown here.
      </p>

      {error ? <pre>{error}</pre> : null}

      <div className="row" style={{ marginTop: 8 }}>
        <label className="muted">Server</label>
        <select value={guildId} onChange={(e) => setGuildId(e.target.value || "")}>
          <option value="">Select a server…</option>
          {guilds.map((g) => (
            <option key={g.guild_id} value={g.guild_id}>
              {g.guild_name ? `${g.guild_name} (${g.guild_id})` : `Unknown guild (${g.guild_id})`}
            </option>
          ))}
        </select>
      </div>

      <div className="grid" style={{ marginTop: 12 }}>
        {products.length === 0 ? (
          <div className="card">
            <p className="muted">No products available.</p>
          </div>
        ) : (
          products.map((p) => (
            <div className="card" key={p.slug}>
              <div style={{ fontWeight: 650 }}>{p.name}</div>
              <div className="muted" style={{ fontSize: 12 }}>
                {p.slug}
              </div>
              <div className="row" style={{ marginTop: 10 }}>
                <Link
                  href={{
                    pathname: `/c/${orgSlug}/p/${p.slug}`,
                    query: guildId ? { guild_id: guildId } : {}
                  }}
                >
                  View / Subscribe
                </Link>
              </div>
            </div>
          ))
        )}
      </div>
      </div>
    </div>
  );
}
