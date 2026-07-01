import Link from "next/link";
import { Suspense } from "react";

import SuccessClient from "./success_client";

export default function CheckoutSuccessPage() {
  return (
    <div className="container">
      <div className="card">
        <h1 style={{ marginTop: 0 }}>PayPal checkout complete</h1>
        <p className="muted">
          If PayPal sends the activation webhook, Relay will grant your role automatically.
        </p>
        <Suspense fallback={<p className="muted">Loading…</p>}>
          <SuccessClient />
        </Suspense>
        <Link href="/">Home</Link>
      </div>
    </div>
  );
}
