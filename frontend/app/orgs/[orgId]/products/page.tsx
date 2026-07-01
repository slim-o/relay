"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { apiGet, apiPost } from "@/lib/backend";

type Faq = { question: string; answer: string };

type Organisation = {
  id: string;
  name: string;
  slug: string;
};

type Product = {
  id: string;
  organisation_id: string;
  name: string;
  slug: string;
  external_ref?: string | null;
  published: boolean;
  cover_image_url?: string | null;
  description?: string | null;
  price_amount?: number | null;
  price_currency?: string | null;
  billing_interval_unit?: string | null;
  billing_interval_count?: number | null;
  faqs?: unknown;
  created_at: string;
  updated_at: string;
};

type ConnectedGuild = {
  id: string;
  organisation_id: string;
  guild_id: string;
  guild_name?: string | null;
  created_at: string;
  updated_at: string;
};

type RoleMapping = {
  id: string;
  organisation_id: string;
  guild_id: string;
  product_id: string;
  role_id: string;
  created_at: string;
  updated_at: string;
};

type DiscordRole = {
  id: string;
  name: string;
  position?: number;
  managed?: boolean;
};

export default function OrgProductsPage({ params }: { params: { orgId: string } }) {
  const orgId = params.orgId;
  const [org, setOrg] = useState<Organisation | null>(null);
  const [products, setProducts] = useState<Product[]>([]);
  const [guilds, setGuilds] = useState<ConnectedGuild[]>([]);
  const [mappings, setMappings] = useState<RoleMapping[]>([]);
  const [guildRoles, setGuildRoles] = useState<Record<string, DiscordRole[]>>({});
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  // Create product
  const [productName, setProductName] = useState("");
  const [productSlug, setProductSlug] = useState("");
  const [externalRef, setExternalRef] = useState("");
  const [productPublished, setProductPublished] = useState(true);
  const [productCoverImageUrl, setProductCoverImageUrl] = useState("");
  const [productDescription, setProductDescription] = useState("");
  const [productPriceAmount, setProductPriceAmount] = useState("");
  const [productPriceCurrency, setProductPriceCurrency] = useState("GBP");
  const [productBillingIntervalUnit, setProductBillingIntervalUnit] = useState("MONTH");
  const [productBillingIntervalCount, setProductBillingIntervalCount] = useState("1");
  const [productFaqs, setProductFaqs] = useState<Faq[]>([]);
  const [faqQuestion, setFaqQuestion] = useState("");
  const [faqAnswer, setFaqAnswer] = useState("");

  // Create mapping
  const [mapGuildId, setMapGuildId] = useState<string | "">("");
  const [mapProductId, setMapProductId] = useState<string | "">("");
  const [mapRoleId, setMapRoleId] = useState<string | "">("");

  // Entitlement action
  const [entGuildId, setEntGuildId] = useState<string | "">("");
  const [entUserId, setEntUserId] = useState<string | "">("");
  const [entProductId, setEntProductId] = useState<string | "">("");
  const [entAction, setEntAction] = useState<"grant" | "revoke">("grant");

  // PayPal checkout
  const [ppGuildId, setPpGuildId] = useState<string | "">("");
  const [ppProductId, setPpProductId] = useState<string | "">("");

  useEffect(() => {
    if (mapGuildId) {
      loadRolesForGuild(mapGuildId).catch((e) => {
        setError(e instanceof Error ? e.message : String(e));
      });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mapGuildId]);

  const addCreateFaq = () => {
    const q = faqQuestion.trim();
    const a = faqAnswer.trim();
    if (!q || !a) return;
    setProductFaqs((prev) => [...prev, { question: q, answer: a }]);
    setFaqQuestion("");
    setFaqAnswer("");
  };

  const load = async () => {
    setError(null);
    setLoading(true);
    try {
      const [o, p, g, m] = await Promise.all([
        apiGet<Organisation>(`/orgs/${orgId}`),
        apiGet<Product[]>(`/orgs/${orgId}/products`),
        apiGet<ConnectedGuild[]>(`/orgs/${orgId}/discord/guilds`),
        apiGet<RoleMapping[]>(`/orgs/${orgId}/discord/role-mappings`)
      ]);
      setOrg(o);
      setProducts(p);
      setGuilds(g);
      setMappings(m);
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

  const createProduct = async () => {
    setError(null);
    setLoading(true);
    try {
      const payload: Record<string, unknown> = {
        name: productName,
        slug: productSlug || undefined,
        external_ref: externalRef || null,
        published: productPublished,
        cover_image_url: productCoverImageUrl || null,
        description: productDescription || null,
        price_currency: productPriceCurrency || null,
        billing_interval_unit: productBillingIntervalUnit || null,
        faqs: productFaqs
      };

      const amt = productPriceAmount.trim();
      if (amt) {
        const parsed = Number.parseFloat(amt);
        if (Number.isFinite(parsed)) payload.price_amount = parsed;
      }

      const cnt = productBillingIntervalCount.trim();
      if (cnt) {
        const parsed = Number.parseInt(cnt, 10);
        if (Number.isFinite(parsed)) payload.billing_interval_count = parsed;
      }

      const created = await apiPost<Product>(`/orgs/${orgId}/products`, {
        ...payload
      });
      setProducts((prev) => [created, ...prev]);
      setProductName("");
      setProductSlug("");
      setExternalRef("");
      setProductPublished(true);
      setProductCoverImageUrl("");
      setProductDescription("");
      setProductPriceAmount("");
      setProductPriceCurrency("GBP");
      setProductBillingIntervalUnit("MONTH");
      setProductBillingIntervalCount("1");
      setProductFaqs([]);
      setFaqQuestion("");
      setFaqAnswer("");
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  };

  const createMapping = async () => {
    setError(null);
    setLoading(true);
    try {
      if (mapGuildId === "" || mapProductId === "" || mapRoleId === "") {
        throw new Error("Pick guild + product and set role_id");
      }
      const created = await apiPost<RoleMapping>(`/orgs/${orgId}/discord/role-mappings`, {
        guild_id: mapGuildId,
        product_id: mapProductId,
        role_id: mapRoleId
      });
      setMappings([created, ...mappings.filter((x) => x.id !== created.id)]);
      setMapRoleId("");
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  };

  const enqueueEntitlement = async () => {
    setError(null);
    setLoading(true);
    try {
      if (entGuildId === "" || entUserId === "" || entProductId === "") {
        throw new Error("Pick guild + product and set user_id");
      }
      const job = await apiPost(
        `/orgs/${orgId}/entitlements`,
        {
          guild_id: entGuildId,
          user_id: entUserId,
          product_id: entProductId,
          action: entAction
        }
      );
      await load();
      return job;
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  };

  const startPayPalCheckout = async () => {
    setError(null);
    setLoading(true);
    try {
      if (ppGuildId === "" || ppProductId === "") {
        throw new Error("Pick guild + product");
      }
      const resp = await apiPost<{ approve_url: string }>(`/paypal/checkout/start`, {
        organisation_id: orgId,
        product_id: ppProductId,
        guild_id: ppGuildId
      });
      window.location.href = resp.approve_url;
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  };

  const mappingByKey = useMemo(() => {
    const map = new Map<string, RoleMapping>();
    for (const m of mappings) map.set(`${m.guild_id}:${m.product_id}`, m);
    return map;
  }, [mappings]);

  const loadRolesForGuild = async (guildId: string) => {
    if (guildRoles[guildId]) return;
    const roles = await apiGet<DiscordRole[]>(`/orgs/${orgId}/discord/guilds/${guildId}/roles`);
    setGuildRoles((prev) => ({ ...prev, [guildId]: roles }));
  };

  return (
    <div>
      <div className="row" style={{ justifyContent: "space-between" }}>
        <div>
          <h1 style={{ margin: 0 }}>Products</h1>
          <div className="muted" style={{ marginTop: 6 }}>
            Create products, map them to Discord roles per connected guild, then grant/revoke by <code>product_id</code>.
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
          <h3 style={{ marginTop: 0 }}>Products</h3>

          <h4>Create product</h4>
          <div className="row" style={{ alignItems: "center" }}>
            <input
              value={productName}
              onChange={(e) => setProductName(e.target.value)}
              placeholder="Name (e.g. Premium Membership)"
              style={{ minWidth: 260 }}
            />
            <input
              value={productSlug}
              onChange={(e) => setProductSlug(e.target.value)}
              placeholder="Slug (optional; e.g. premium)"
              style={{ minWidth: 200 }}
            />
            <label className="muted" style={{ fontSize: 13, display: "flex", alignItems: "center", gap: 8 }}>
              <input
                type="checkbox"
                checked={productPublished}
                onChange={(e) => setProductPublished(e.target.checked)}
              />
              Published
            </label>
          </div>

          <div className="row">
            <input
              value={externalRef}
              onChange={(e) => setExternalRef(e.target.value)}
              placeholder="external_ref (optional; e.g. PayPal plan_id)"
              style={{ minWidth: 320 }}
            />
            <input
              value={productCoverImageUrl}
              onChange={(e) => setProductCoverImageUrl(e.target.value)}
              placeholder="Cover image URL (optional)"
              style={{ minWidth: 320 }}
            />
          </div>

          <div style={{ marginTop: 10 }}>
            <textarea
              value={productDescription}
              onChange={(e) => setProductDescription(e.target.value)}
              placeholder="Description (shows on the public product page)"
              style={{ width: "100%", minHeight: 90 }}
            />
          </div>

          <div className="row" style={{ marginTop: 10, flexWrap: "wrap" }}>
            <input
              value={productPriceAmount}
              onChange={(e) => setProductPriceAmount(e.target.value)}
              placeholder="Price amount (e.g. 99.99)"
              style={{ width: 200 }}
            />
            <select value={productPriceCurrency} onChange={(e) => setProductPriceCurrency(e.target.value)}>
              <option value="GBP">GBP</option>
              <option value="USD">USD</option>
              <option value="EUR">EUR</option>
            </select>
            <input
              value={productBillingIntervalCount}
              onChange={(e) => setProductBillingIntervalCount(e.target.value)}
              placeholder="Interval count"
              style={{ width: 140 }}
            />
            <select value={productBillingIntervalUnit} onChange={(e) => setProductBillingIntervalUnit(e.target.value)}>
              <option value="MONTH">MONTH</option>
              <option value="YEAR">YEAR</option>
            </select>
            <button className="primary" onClick={createProduct} disabled={!productName || loading}>
              Create
            </button>
          </div>

          <div style={{ marginTop: 12 }}>
            <div style={{ fontWeight: 650, marginBottom: 6 }}>FAQs</div>
            {productFaqs.length === 0 ? <div className="muted">No FAQs yet.</div> : null}
            {productFaqs.map((f, idx) => (
              <div
                key={`${f.question}:${idx}`}
                style={{ padding: "10px 0", borderTop: "1px solid rgba(255,255,255,0.08)" }}
              >
                <div style={{ fontWeight: 650 }}>{f.question}</div>
                <div className="muted" style={{ fontSize: 12, whiteSpace: "pre-wrap" }}>
                  {f.answer}
                </div>
                <button
                  onClick={() => setProductFaqs((prev) => prev.filter((_, i) => i !== idx))}
                  disabled={loading}
                  style={{ marginTop: 8 }}
                >
                  Remove
                </button>
              </div>
            ))}

            <div className="row" style={{ marginTop: 10, alignItems: "flex-start" }}>
              <input
                value={faqQuestion}
                onChange={(e) => setFaqQuestion(e.target.value)}
                placeholder="Question"
                style={{ minWidth: 240 }}
              />
              <textarea
                value={faqAnswer}
                onChange={(e) => setFaqAnswer(e.target.value)}
                placeholder="Answer"
                style={{ flex: 1, minHeight: 60 }}
              />
              <button onClick={addCreateFaq} disabled={loading || !faqQuestion.trim() || !faqAnswer.trim()}>
                Add FAQ
              </button>
            </div>
          </div>

          <h4 style={{ marginTop: 18 }}>Existing products</h4>
          {products.length === 0 ? (
            <p className="muted">No products yet.</p>
          ) : (
            products.map((p) => (
              <div key={p.id} style={{ padding: "10px 0", borderTop: "1px solid rgba(255,255,255,0.08)" }}>
                <div className="row" style={{ justifyContent: "space-between" }}>
                  <div>
                    <div style={{ fontWeight: 650 }}>{p.name}</div>
                    <div className="muted" style={{ fontSize: 12 }}>
                      slug={p.slug} • {p.published ? "published" : "draft"}
                      {p.external_ref ? ` • external_ref=${p.external_ref}` : ""}
                    </div>
                    {org?.slug ? (
                      <div className="muted" style={{ fontSize: 12 }}>
                        Public:{" "}
                        <Link href={`/c/${org.slug}/p/${p.slug}`}>
                          /c/{org.slug}/p/{p.slug}
                        </Link>
                      </div>
                    ) : null}
                  </div>
                  <div className="row">
                    <Link className="btn" href={`/orgs/${orgId}/products/${p.id}`}>
                      Edit
                    </Link>
                  </div>
                </div>
                <div className="muted" style={{ fontSize: 12 }}>
                  {p.id}
                </div>
              </div>
            ))
          )}
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>Role Mapping</h3>
          <p className="muted" style={{ marginTop: 0 }}>
            Map a product to a Discord role ID (per guild). Role ID still needs copying from Discord for now.
          </p>

          <div className="row">
            <select value={mapGuildId} onChange={(e) => setMapGuildId(e.target.value || "")}>
              <option value="">Select guild…</option>
              {guilds.map((g) => (
                <option key={g.guild_id} value={g.guild_id}>
                  {g.guild_name ? `${g.guild_name} (${g.guild_id})` : `Unknown guild (${g.guild_id})`}
                </option>
              ))}
            </select>

            <select value={mapProductId} onChange={(e) => setMapProductId(e.target.value || "")}>
              <option value="">Select product…</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>

            {mapGuildId ? (
              <select value={mapRoleId} onChange={(e) => setMapRoleId(e.target.value || "")}>
                <option value="">Select role…</option>
                {(guildRoles[mapGuildId] ?? [])
                  .filter((r) => r.name !== "@everyone")
                  .filter((r) => !r.managed)
                  .map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.name}
                    </option>
                  ))}
              </select>
            ) : (
              <input
                value={mapRoleId}
                onChange={(e) => setMapRoleId(e.target.value || "")}
                placeholder="role_id"
                style={{ width: 180 }}
              />
            )}

            <button className="primary" onClick={createMapping} disabled={loading}>
              Save mapping
            </button>
          </div>

          {mapGuildId ? (
            <div className="muted" style={{ marginTop: 8, fontSize: 12 }}>
              Guild ID: {mapGuildId}
            </div>
          ) : null}

          <h4>Existing mappings</h4>
          {mappings.length === 0 ? (
            <p className="muted">No mappings yet.</p>
          ) : (
            mappings.map((m) => (
              <div key={m.id} style={{ padding: "10px 0", borderTop: "1px solid rgba(255,255,255,0.08)" }}>
                <div style={{ fontWeight: 650 }}>
                  guild {m.guild_id} → role {m.role_id}
                </div>
                <div className="muted" style={{ fontSize: 12 }}>
                  product {m.product_id}
                </div>
              </div>
            ))
          )}
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>Grant / Revoke</h3>
          <p className="muted" style={{ marginTop: 0 }}>
            This calls <code>POST /orgs/{orgId}/entitlements</code> and the worker will execute the Discord job.
          </p>

          <div className="row">
            <select value={entGuildId} onChange={(e) => setEntGuildId(e.target.value || "")}>
              <option value="">Select guild…</option>
              {guilds.map((g) => (
                <option key={g.guild_id} value={g.guild_id}>
                  {g.guild_name ? `${g.guild_name} (${g.guild_id})` : `Unknown guild (${g.guild_id})`}
                </option>
              ))}
            </select>
            {entGuildId ? <div className="muted" style={{ fontSize: 12 }}>Guild ID: {entGuildId}</div> : null}

            <select value={entProductId} onChange={(e) => setEntProductId(e.target.value || "")}>
              <option value="">Select product…</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>

            <input
              value={entUserId}
              onChange={(e) => setEntUserId(e.target.value || "")}
              placeholder="user_id"
              style={{ width: 180 }}
            />

            <select value={entAction} onChange={(e) => setEntAction(e.target.value as "grant" | "revoke")}>
              <option value="grant">grant</option>
              <option value="revoke">revoke</option>
            </select>

            <button className="primary" onClick={enqueueEntitlement} disabled={loading}>
              Enqueue
            </button>
          </div>

          <div style={{ marginTop: 10 }} className="muted">
            Selected mapping:{" "}
            {entGuildId !== "" && entProductId !== ""
              ? mappingByKey.get(`${entGuildId}:${entProductId}`)
                ? `role_id=${mappingByKey.get(`${entGuildId}:${entProductId}`)!.role_id}`
                : "none"
              : "—"}
          </div>
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>PayPal Checkout (for me)</h3>
          <p className="muted" style={{ marginTop: 0 }}>
            Starts a PayPal subscription checkout and stores a Relay session id in PayPal <code>custom_id</code>.
            Requires <code>product.external_ref</code> to be set to a PayPal <code>plan_id</code>.
          </p>

          <div className="row">
            <select value={ppGuildId} onChange={(e) => setPpGuildId(e.target.value || "")}>
              <option value="">Select guild…</option>
              {guilds.map((g) => (
                <option key={g.guild_id} value={g.guild_id}>
                  {g.guild_name ? `${g.guild_name} (${g.guild_id})` : `Unknown guild (${g.guild_id})`}
                </option>
              ))}
            </select>
            {ppGuildId ? <div className="muted" style={{ fontSize: 12 }}>Guild ID: {ppGuildId}</div> : null}

            <select value={ppProductId} onChange={(e) => setPpProductId(e.target.value || "")}>
              <option value="">Select product…</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>

            <button className="primary" onClick={startPayPalCheckout} disabled={loading}>
              Continue to PayPal
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
