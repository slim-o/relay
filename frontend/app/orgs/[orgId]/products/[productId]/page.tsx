"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { apiGet, apiPatch } from "@/lib/backend";

import styles from "./page.module.css";

type Faq = { question: string; answer: string };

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
};

function normalizeFaqs(raw: unknown): Faq[] {
  if (!Array.isArray(raw)) return [];
  return raw
    .map((x) => {
      const obj = x as Record<string, unknown>;
      const question = String(obj.question ?? obj.q ?? obj.title ?? "").trim();
      const answer = String(obj.answer ?? obj.a ?? obj.body ?? "").trim();
      return { question, answer };
    })
    .filter((x) => x.question && x.answer);
}

export default function ProductEditPage({
  params
}: {
  params: { orgId: string; productId: string };
}) {
  const orgId = params.orgId;
  const productId = params.productId;

  const [product, setProduct] = useState<Product | null>(null);
  const [draft, setDraft] = useState<{
    name: string;
    slug: string;
    external_ref: string;
    published: boolean;
    cover_image_url: string;
    description: string;
    price_amount: string;
    price_currency: string;
    billing_interval_unit: string;
    billing_interval_count: string;
    faqs: Faq[];
  } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(false);

  const [faqQuestion, setFaqQuestion] = useState("");
  const [faqAnswer, setFaqAnswer] = useState("");

  const load = async () => {
    setError(null);
    setLoading(true);
    try {
      const p = await apiGet<Product>(`/orgs/${orgId}/products/${productId}`);
      setProduct(p);
      setDraft({
        name: p.name ?? "",
        slug: p.slug ?? "",
        external_ref: (p.external_ref ?? "") as string,
        published: !!p.published,
        cover_image_url: (p.cover_image_url ?? "") as string,
        description: (p.description ?? "") as string,
        price_amount: p.price_amount == null ? "" : String(p.price_amount),
        price_currency: (p.price_currency ?? "GBP") as string,
        billing_interval_unit: (p.billing_interval_unit ?? "MONTH") as string,
        billing_interval_count: p.billing_interval_count == null ? "1" : String(p.billing_interval_count),
        faqs: normalizeFaqs(p.faqs)
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [orgId, productId]);

  const priceDisplay = useMemo(() => {
    if (!draft) return null;
    const amountRaw = draft.price_amount.trim();
    const currency = draft.price_currency;
    if (!amountRaw || !currency) return null;
    const amount = Number.parseFloat(amountRaw);
    if (!Number.isFinite(amount)) return null;

    let formatted = `${amount} ${currency}`;
    try {
      formatted = new Intl.NumberFormat(undefined, { style: "currency", currency }).format(amount);
    } catch {
      // ignore
    }

    const unit = (draft.billing_interval_unit ?? "").toLowerCase();
    const count = Number.parseInt(draft.billing_interval_count || "1", 10) || 1;
    if (unit === "month" || unit === "year") {
      if (count === 1) return `${formatted} / ${unit}`;
      return `${formatted} / ${count} ${unit}${count === 1 ? "" : "s"}`;
    }
    return formatted;
  }, [draft]);

  const addFaq = () => {
    const q = faqQuestion.trim();
    const a = faqAnswer.trim();
    if (!draft || !q || !a) return;
    setDraft({ ...draft, faqs: [...draft.faqs, { question: q, answer: a }] });
    setFaqQuestion("");
    setFaqAnswer("");
  };

  const save = async () => {
    if (!draft) return;
    setError(null);
    setSaving(true);
    try {
      const payload: Record<string, unknown> = {
        name: draft.name,
        slug: draft.slug,
        external_ref: draft.external_ref,
        published: draft.published,
        cover_image_url: draft.cover_image_url,
        description: draft.description,
        price_currency: draft.price_currency,
        billing_interval_unit: draft.billing_interval_unit,
        faqs: draft.faqs
      };

      const amt = draft.price_amount.trim();
      if (amt) {
        const parsed = Number.parseFloat(amt);
        if (Number.isFinite(parsed)) payload.price_amount = parsed;
      }

      const cnt = draft.billing_interval_count.trim();
      if (cnt) {
        const parsed = Number.parseInt(cnt, 10);
        if (Number.isFinite(parsed)) payload.billing_interval_count = parsed;
      }

      const updated = await apiPatch<Product>(`/orgs/${orgId}/products/${productId}`, payload);
      setProduct(updated);
      setDraft({
        name: updated.name ?? "",
        slug: updated.slug ?? "",
        external_ref: (updated.external_ref ?? "") as string,
        published: !!updated.published,
        cover_image_url: (updated.cover_image_url ?? "") as string,
        description: (updated.description ?? "") as string,
        price_amount: updated.price_amount == null ? "" : String(updated.price_amount),
        price_currency: (updated.price_currency ?? "GBP") as string,
        billing_interval_unit: (updated.billing_interval_unit ?? "MONTH") as string,
        billing_interval_count: updated.billing_interval_count == null ? "1" : String(updated.billing_interval_count),
        faqs: normalizeFaqs(updated.faqs)
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <div className={styles.header}>
        <div className={styles.titleWrap}>
          <div className={styles.titleRow}>
            <Link className={styles.back} href={`/orgs/${orgId}/products`}>
              ← Products
            </Link>
          </div>
          <div className={styles.h1}>Edit product</div>
          <div className={styles.muted}>
            {product ? (
              <>
                {product.name} <span className={styles.muted}>• {product.id}</span>
              </>
            ) : (
              "Loading…"
            )}
          </div>
        </div>

        <div className={styles.actions}>
          <button onClick={load} disabled={loading || saving}>
            Refresh
          </button>
          <button className="primary" onClick={save} disabled={saving || loading || !draft?.name.trim()}>
            Save product
          </button>
        </div>
      </div>

      {error ? <pre style={{ marginTop: 12 }}>{error}</pre> : null}

      <div className={styles.page}>
        <section className={styles.left}>
          <div className={styles.card}>
            <div className={styles.sectionTitle}>Product details</div>

            <div className={styles.field}>
              <div className={styles.labelRow}>
                <div className={styles.label}>Name</div>
              </div>
              <input
                value={draft?.name ?? ""}
                onChange={(e) => setDraft((prev) => (prev ? { ...prev, name: e.target.value } : prev))}
                placeholder="Premium Membership"
              />
            </div>

            <div className={styles.row}>
              <div className={styles.field} style={{ flex: 1, minWidth: 240 }}>
                <div className={styles.label}>Slug</div>
                <input
                  value={draft?.slug ?? ""}
                  onChange={(e) => setDraft((prev) => (prev ? { ...prev, slug: e.target.value } : prev))}
                  placeholder="premium"
                />
              </div>
              <label className={styles.toggle}>
                <input
                  type="checkbox"
                  checked={draft?.published ?? false}
                  onChange={(e) => setDraft((prev) => (prev ? { ...prev, published: e.target.checked } : prev))}
                />
                <span className={styles.label}>Visible</span>
              </label>
            </div>

            <div className={styles.field}>
              <div className={styles.label}>Cover image URL</div>
              <input
                value={draft?.cover_image_url ?? ""}
                onChange={(e) => setDraft((prev) => (prev ? { ...prev, cover_image_url: e.target.value } : prev))}
                placeholder="https://…"
              />
            </div>

            <div className={styles.field}>
              <div className={styles.label}>Description</div>
              <textarea
                className={styles.textarea}
                value={draft?.description ?? ""}
                onChange={(e) => setDraft((prev) => (prev ? { ...prev, description: e.target.value } : prev))}
                placeholder="Describe your product offering…"
              />
            </div>
          </div>

          <div className={styles.card} style={{ marginTop: 12 }}>
            <div className={styles.sectionTitle}>Pricing</div>
            <div className={styles.row}>
              <input
                value={draft?.price_amount ?? ""}
                onChange={(e) => setDraft((prev) => (prev ? { ...prev, price_amount: e.target.value } : prev))}
                placeholder="99.99"
                style={{ width: 160 }}
              />
              <select
                value={draft?.price_currency ?? "GBP"}
                onChange={(e) => setDraft((prev) => (prev ? { ...prev, price_currency: e.target.value } : prev))}
              >
                <option value="GBP">GBP</option>
                <option value="USD">USD</option>
                <option value="EUR">EUR</option>
              </select>
              <input
                value={draft?.billing_interval_count ?? "1"}
                onChange={(e) =>
                  setDraft((prev) => (prev ? { ...prev, billing_interval_count: e.target.value } : prev))
                }
                placeholder="1"
                style={{ width: 80 }}
              />
              <select
                value={draft?.billing_interval_unit ?? "MONTH"}
                onChange={(e) =>
                  setDraft((prev) => (prev ? { ...prev, billing_interval_unit: e.target.value } : prev))
                }
              >
                <option value="MONTH">month</option>
                <option value="YEAR">year</option>
              </select>
            </div>

            <div className={styles.field} style={{ marginTop: 10, marginBottom: 0 }}>
              <div className={styles.label}>PayPal plan_id (external_ref)</div>
              <input
                value={draft?.external_ref ?? ""}
                onChange={(e) => setDraft((prev) => (prev ? { ...prev, external_ref: e.target.value } : prev))}
                placeholder="P-…"
              />
            </div>
          </div>

          <div className={styles.card} style={{ marginTop: 12 }}>
            <div className={styles.sectionTitle}>FAQs</div>
            <div className={styles.faqList}>
              {(draft?.faqs ?? []).length === 0 ? <div className={styles.muted}>No FAQs yet.</div> : null}
              {(draft?.faqs ?? []).map((f, idx) => (
                <div key={`${f.question}:${idx}`} className={styles.faqItem}>
                  <div className={styles.faqQ}>{f.question}</div>
                  <div className={styles.faqA}>{f.answer}</div>
                  <div className={styles.row} style={{ marginTop: 10 }}>
                    <button
                      onClick={() =>
                        setDraft((prev) =>
                          prev ? { ...prev, faqs: prev.faqs.filter((_, i) => i !== idx) } : prev
                        )
                      }
                      disabled={saving || loading}
                    >
                      Remove
                    </button>
                  </div>
                </div>
              ))}
            </div>

            <div className={styles.row} style={{ marginTop: 12, alignItems: "flex-start" }}>
              <input
                value={faqQuestion}
                onChange={(e) => setFaqQuestion(e.target.value)}
                placeholder="Question"
                style={{ minWidth: 220 }}
              />
              <textarea
                value={faqAnswer}
                onChange={(e) => setFaqAnswer(e.target.value)}
                placeholder="Answer"
                style={{ flex: 1, minHeight: 60 }}
              />
              <button onClick={addFaq} disabled={saving || loading || !faqQuestion.trim() || !faqAnswer.trim()}>
                Add
              </button>
            </div>
          </div>
        </section>

        <aside className={styles.right}>
          <div className={styles.card}>
            <div className={styles.previewLabel}>Member preview</div>
            <div className={styles.previewCard}>
              <div className={styles.previewImg} aria-hidden>
                {draft?.cover_image_url ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img className={styles.previewImgEl} src={draft.cover_image_url} alt="" />
                ) : null}
              </div>
              <div className={styles.previewBody}>
                <div className={styles.previewTitle}>{draft?.name ?? "Product"}</div>
                <div className={styles.previewPrice}>{priceDisplay ?? "Price shown at checkout"}</div>
                <button className={styles.cta} disabled>
                  Join now
                </button>
              </div>
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}
