"use client";

import { useSearchParams } from "next/navigation";

export default function SuccessClient() {
  const params = useSearchParams();
  const sessionId = params.get("session_id");
  return <p className="muted">session_id: {sessionId ?? "(missing)"}</p>;
}

