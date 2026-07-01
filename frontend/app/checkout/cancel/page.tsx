import Link from "next/link";
import { Suspense } from "react";

import CancelClient from "./cancel_client";

export default function CheckoutCancelPage() {
  return (
    <div className="container">
      <div className="card">
        <h1 style={{ marginTop: 0 }}>PayPal checkout cancelled</h1>
        <Suspense fallback={<p className="muted">Loading…</p>}>
          <CancelClient />
        </Suspense>
        <Link href="/">Home</Link>
      </div>
    </div>
  );
}
