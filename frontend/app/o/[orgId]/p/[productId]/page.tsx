"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useMemo, useState } from "react";

import { apiPost, BACKEND_URL } from "@/lib/backend";

export default function PublicProductPage({ params }: { params: { orgId: string; productId: string } }) {
  const { orgId, productId } = params;
  const search = useSearchParams();
  const guildId = search.get("guild_id") ?? "";

  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const loginUrl = useMemo(() => {
    const next = encodeURIComponent(`http://127.0.0.1:3000/o/${orgId}/p/${productId}?guild_id=${guildId}`);
    return `${BACKEND_URL}/auth/discord/login?next=${next}`;
  }, [guildId, orgId, productId]);

  async function subscribe() {
    setError(null);
    setLoading(true);
    try {
      if (!guildId) throw new Error("Missing guild_id. Go back and pick a server.");

      const resp = await apiPost<{ approve_url: string }>(`/paypal/checkout/start`, {
        organisation_id: orgId,
        product_id: productId,
        guild_id: guildId
      });
      window.location.href = resp.approve_url;
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      // If not logged in, backend returns 401; prompt login.
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="card">
      <div className="row" style={{ justifyContent: "space-between" }}>
        <h1 style={{ margin: 0 }}>Subscribe</h1>
        <div className="row">
          <Link href={`/o/${orgId}`}>Back</Link>
          <Link href="/account">My Account</Link>
        </div>
      </div>

      <p className="muted">
        Product: <code>{productId}</code>
      </p>
      <p className="muted">
        Server: <code>{guildId || "(not selected)"}</code>
      </p>

      <div className="row">
        <button className="primary" onClick={subscribe} disabled={loading}>
          Continue to PayPal
        </button>
        <a href={loginUrl}>
          <button>Sign in with Discord</button>
        </a>
      </div>

      {error ? (
        <pre style={{ marginTop: 12 }}>
          {error}
          {"\n\n"}
          If this says “Not authenticated”, click “Sign in with Discord” and try again.
        </pre>
      ) : null}
    </div>
  );
}

