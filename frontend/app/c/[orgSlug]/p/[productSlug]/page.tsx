"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { apiPost, BACKEND_URL } from "@/lib/backend";

import styles from "./page.module.css";

type PublicOrg = { id: string; name: string; slug: string };
type PublicProductDetail = {
  id: string;
  name: string;
  slug: string;
  cover_image_url?: string | null;
  description?: string | null;
  price_amount?: number | null;
  price_currency?: string | null;
  billing_interval_unit?: string | null;
  billing_interval_count?: number | null;
  faqs?: Array<Record<string, unknown>> | null;
};
type PublicGuild = { guild_id: string; guild_name?: string | null };

export default function PublicProductBySlugPage({
  params
}: {
  params: { orgSlug: string; productSlug: string };
}) {
  const { orgSlug, productSlug } = params;
  const search = useSearchParams();
  const guildId = search.get("guild_id") ?? "";

  const [org, setOrg] = useState<PublicOrg | null>(null);
  const [product, setProduct] = useState<PublicProductDetail | null>(null);
  const [guildName, setGuildName] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const loginUrl = useMemo(() => {
    const next = encodeURIComponent(
      `${window.location.origin}/c/${orgSlug}/p/${productSlug}?guild_id=${guildId}`
    );
    return `${BACKEND_URL}/auth/discord/login?next=${next}`;
  }, [guildId, orgSlug, productSlug]);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setError(null);
      try {
        const fetchJson = async (url: string) => {
          const resp = await fetch(url);
          const text = await resp.text();
          if (!resp.ok) throw new Error(`${resp.status} ${resp.statusText}: ${text}`);
          return text ? (JSON.parse(text) as unknown) : null;
        };

        const [o, p, guilds] = await Promise.all([
          fetchJson(`${BACKEND_URL}/public/c/${orgSlug}`),
          fetchJson(`${BACKEND_URL}/public/c/${orgSlug}/products/${productSlug}`),
          fetchJson(`${BACKEND_URL}/public/c/${orgSlug}/guilds`)
        ]);

        if (cancelled) return;

        setOrg(o as PublicOrg);
        setProduct(p as PublicProductDetail);
        const g = (guilds as PublicGuild[]).find((x) => x.guild_id === guildId) ?? null;
        setGuildName(g?.guild_name ?? null);
      } catch (e) {
        if (cancelled) return;
        setError(e instanceof Error ? e.message : String(e));
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [guildId, orgSlug, productSlug]);

  async function subscribe() {
    setError(null);
    setLoading(true);
    try {
      if (!guildId) throw new Error("Missing guild_id. Go back and pick a server.");

      const resp = await apiPost<{ approve_url: string }>(
        `/paypal/checkout/start/by-slug`,
        {
          org_slug: orgSlug,
          product_slug: productSlug,
          guild_id: guildId
        }
      );
      window.location.href = resp.approve_url;
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  const priceDisplay = useMemo(() => {
    if (product?.price_amount == null || !product?.price_currency) return null;
    const amount = product.price_amount;
    const currency = product.price_currency;

    let formatted = `${amount} ${currency}`;
    try {
      formatted = new Intl.NumberFormat(undefined, { style: "currency", currency }).format(amount);
    } catch {
      // ignore
    }

    const unit = (product.billing_interval_unit ?? "").toLowerCase();
    const count = product.billing_interval_count ?? 1;
    if (unit === "month" || unit === "year") {
      if (count === 1) return `${formatted} / ${unit}`;
      return `${formatted} / ${count} ${unit}${count === 1 ? "" : "s"}`;
    }

    return formatted;
  }, [product?.billing_interval_count, product?.billing_interval_unit, product?.price_amount, product?.price_currency]);

  const faqs = useMemo(() => {
    const raw = product?.faqs ?? [];
    if (!Array.isArray(raw)) return [];
    return raw
      .map((x) => {
        const obj = x as Record<string, unknown>;
        const q = (obj.question ?? obj.q ?? obj.title ?? "") as string;
        const a = (obj.answer ?? obj.a ?? obj.body ?? "") as string;
        return { q: String(q || "").trim(), a: String(a || "").trim() };
      })
      .filter((x) => x.q && x.a);
  }, [product?.faqs]);

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <div className={styles.headerInner}>
          <div className={styles.brand}>
            <div className={styles.brandMark} />
            <div className={styles.brandText}>Relay</div>
          </div>
          <nav className={styles.nav}>
            <Link href="/account" className={styles.navLink}>
              My account
            </Link>
            <a className={styles.navLink} href={loginUrl}>
              Sign in
            </a>
          </nav>
        </div>
      </header>

      <div className={styles.shell}>
        <div className={styles.topbar}>
          <Link href={`/c/${orgSlug}`} className={styles.backLink}>
            ← Back
          </Link>
          <div className={styles.titleRow}>
            <div className={styles.avatar} aria-hidden />
            <div>
              <div className={styles.orgName}>{org?.name ?? orgSlug}</div>
              <div className={styles.productName}>{product?.name ?? productSlug}</div>
            </div>
          </div>
        </div>

        <main className={styles.mainGrid}>
          <section className={styles.left}>
            <div className={styles.heroCard}>
              <div className={styles.heroMedia}>
                {product?.cover_image_url ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img className={styles.heroImg} src={product.cover_image_url} alt="" />
                ) : null}
                <div className={styles.heroOverlay}>
                  <div className={styles.heroText}>
                    <div className={styles.heroKicker}>{org?.name ?? orgSlug}</div>
                    <div className={styles.heroHeading}>{product?.name ?? productSlug}</div>
                    <div className={styles.heroSub}>
                      {product?.description
                        ? product.description
                        : "Simple checkout + automatic Discord access. Add full descriptions/images later."}
                    </div>
                  </div>
                </div>
              </div>

              <div className={styles.metaRow}>
                <div className={styles.metaItem}>
                  <span className={styles.metaLabel}>Server</span>
                  <span className={styles.metaValue}>
                    {guildName ? `${guildName} (${guildId})` : guildId || "Select a server"}
                  </span>
                </div>
                <div className={styles.metaDivider} />
                <div className={styles.metaItem}>
                  <span className={styles.metaLabel}>Billing</span>
                  <span className={styles.metaValue}>{priceDisplay ?? "Subscription (PayPal)"}</span>
                </div>
                <div className={styles.metaDivider} />
                <div className={styles.metaItem}>
                  <span className={styles.metaLabel}>Reviews</span>
                  <span className={styles.metaValue}>Coming soon</span>
                </div>
              </div>
            </div>

            <div className={styles.section}>
              <h2 className={styles.h2}>About</h2>
              <p className={styles.p}>
                {product?.description
                  ? product.description
                  : "This product page is ready for your real description, cover image, price display, and FAQs."}
              </p>
              <ul className={styles.bullets}>
                <li>Instant access after PayPal activation</li>
                <li>Auto role grant/revoke via webhooks</li>
                <li>Manage subscriptions in “My account”</li>
              </ul>
            </div>

            <div className={styles.section}>
              <h2 className={styles.h2}>Frequently asked questions</h2>
              <div className={styles.faq}>
                {faqs.length === 0 ? (
                  <div className={styles.p}>No FAQs added yet.</div>
                ) : (
                  faqs.map((f) => (
                    <details key={f.q} className={styles.faqItem}>
                      <summary>{f.q}</summary>
                      <div className={styles.faqBody}>{f.a}</div>
                    </details>
                  ))
                )}
              </div>
            </div>
          </section>

          <aside className={styles.right}>
            <div className={styles.buyCard}>
              <div className={styles.buyImage} aria-hidden>
                {product?.cover_image_url ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img className={styles.buyImg} src={product.cover_image_url} alt="" />
                ) : null}
              </div>
              <div className={styles.buyBody}>
                <div className={styles.ratingRow}>
                  <span className={styles.stars}>★★★★★</span>
                  <span className={styles.ratingText}>5.0 (0)</span>
                </div>
                <div className={styles.buyTitle}>{product?.name ?? productSlug}</div>
                <div className={styles.buyPrice}>{priceDisplay ?? "Price shown at checkout"}</div>

                <button className={styles.cta} onClick={subscribe} disabled={loading}>
                  Join now
                </button>

                <div className={styles.helper}>
                  {guildId ? (
                    <span>
                      Server: <span className={styles.helperStrong}>{guildName ?? "Selected"}</span>
                    </span>
                  ) : (
                    <span>
                      Go back and pick a server on <Link href={`/c/${orgSlug}`}>the org page</Link>.
                    </span>
                  )}
                </div>
              </div>
            </div>

            <div className={styles.poweredBy}>Powered by Relay</div>
          </aside>
        </main>

        {error ? (
          <div className={styles.errorCard}>
            <pre className={styles.errorPre}>
              {error}
              {"\n\n"}
              If this says “Not authenticated”, click “Sign in” in the top bar and try again.
            </pre>
          </div>
        ) : null}
      </div>
    </div>
  );
}
