"use client";

import { useEffect, useState } from "react";

import { apiGet, apiPut } from "@/lib/backend";

type PayPalConfig = {
  id: string;
  organisation_id: string;
  environment: "sandbox" | "live";
  client_id: string;
  webhook_id?: string | null;
  created_at: string;
  updated_at: string;
};

export default function PayPalProviderPage({ params }: { params: { orgId: string } }) {
  const orgId = params.orgId;
  const [existing, setExisting] = useState<PayPalConfig | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const [environment, setEnvironment] = useState<"sandbox" | "live">("sandbox");
  const [clientId, setClientId] = useState("");
  const [clientSecret, setClientSecret] = useState("");
  const [webhookId, setWebhookId] = useState("");

  const load = async () => {
    setError(null);
    setLoading(true);
    try {
      const cfg = await apiGet<PayPalConfig>(`/orgs/${orgId}/providers/paypal`);
      setExisting(cfg);
      setEnvironment(cfg.environment);
      setClientId(cfg.client_id);
      setWebhookId(cfg.webhook_id ?? "");
    } catch (e) {
      // If not configured yet, backend returns 400. Keep existing=null.
      setExisting(null);
      const msg = e instanceof Error ? e.message : String(e);
      if (!msg.includes("PayPal not configured")) setError(msg);
    } finally {
      setLoading(false);
    }
  };

  const save = async () => {
    setError(null);
    setLoading(true);
    try {
      const body: Record<string, unknown> = {
        environment,
        webhook_id: webhookId || null
      };

      if (clientId) body.client_id = clientId;
      if (clientSecret) body.client_secret = clientSecret;

      const cfg = await apiPut<PayPalConfig>(`/orgs/${orgId}/providers/paypal`, body);
      setExisting(cfg);
      setClientId(cfg.client_id);
      setWebhookId(cfg.webhook_id ?? "");
      setClientSecret("");
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [orgId]);

  return (
    <div>
      <div className="row" style={{ justifyContent: "space-between" }}>
        <div>
          <h1 style={{ margin: 0 }}>PayPal</h1>
          <div className="muted" style={{ marginTop: 6 }}>
            Store PayPal settings for this org. You can update <code>webhook_id</code> without re-entering the secret.
          </div>
        </div>

        <div className="row">
          <button onClick={load} disabled={loading}>
            Refresh
          </button>
          <button className="primary" onClick={save} disabled={loading}>
            Save
          </button>
        </div>
      </div>

      {error ? <pre style={{ marginTop: 12 }}>{error}</pre> : null}

      <div className="grid" style={{ marginTop: 12 }}>
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Configuration</h3>
          <div className="row">
            <label className="muted">Environment</label>
            <select value={environment} onChange={(e) => setEnvironment(e.target.value as "sandbox" | "live")}>
              <option value="sandbox">sandbox</option>
              <option value="live">live</option>
            </select>
          </div>

          <div className="row" style={{ marginTop: 10 }}>
            <input
              value={clientId}
              onChange={(e) => setClientId(e.target.value)}
              placeholder="client_id"
              style={{ minWidth: 420 }}
            />
          </div>

          <div className="row" style={{ marginTop: 10 }}>
            <input
              value={clientSecret}
              onChange={(e) => setClientSecret(e.target.value)}
              placeholder="client_secret (leave blank to keep existing)"
              style={{ minWidth: 420 }}
            />
          </div>

          <div className="row" style={{ marginTop: 10 }}>
            <input
              value={webhookId}
              onChange={(e) => setWebhookId(e.target.value)}
              placeholder="webhook_id (from PayPal)"
              style={{ minWidth: 420 }}
            />
          </div>

          <p className="muted" style={{ marginBottom: 0 }}>
            Tip: don’t use a public tunnel for admin config pages—enter secrets only on your local backend URL.
          </p>
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>Stored</h3>
          {existing ? <pre>{JSON.stringify(existing, null, 2)}</pre> : <p className="muted">Not configured yet.</p>}
        </div>
      </div>
    </div>
  );
}
