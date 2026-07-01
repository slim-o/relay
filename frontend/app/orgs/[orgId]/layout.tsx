import type { ReactNode } from "react";

import Link from "next/link";

import styles from "./org-shell.module.css";

export default function OrgLayout({
  params,
  children
}: {
  params: { orgId: string };
  children: ReactNode;
}) {
  const orgId = params.orgId;

  return (
    <div className={styles.page}>
      <aside className={styles.sidebar}>
        <div className={styles.brand}>
          <div className={styles.brandMark} aria-hidden />
          <div className={styles.brandText}>Relay</div>
        </div>

        <div className={styles.orgBox}>
          <div className={styles.orgLabel}>Organisation</div>
          <div className={styles.orgValue}>{orgId}</div>
        </div>

        <nav className={styles.nav}>
          <Link className={styles.navItem} href={`/orgs/${orgId}/products`}>
            Products
          </Link>
          <Link className={styles.navItem} href={`/orgs/${orgId}/guilds`}>
            Guilds
          </Link>
          <Link className={styles.navItem} href={`/orgs/${orgId}/providers/paypal`}>
            PayPal
          </Link>
        </nav>

        <div className={styles.sidebarFooter}>
          <Link className={styles.navItem} href="/orgs">
            ← All orgs
          </Link>
          <Link className={styles.navItem} href="/">
            Home
          </Link>
        </div>
      </aside>

      <div className={styles.content}>
        <header className={styles.topbar}>
          <div className={styles.searchWrap}>
            <input className={styles.search} placeholder="Search" />
          </div>
          <div className={styles.topActions}>
            <Link className={styles.topLink} href="/account">
              Account
            </Link>
          </div>
        </header>

        <main className={styles.main}>{children}</main>
      </div>
    </div>
  );
}

