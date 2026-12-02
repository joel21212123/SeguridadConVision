import { createClient } from "npm:@supabase/supabase-js@2.120.0";

const bucket = "training-private";
const respond = (body: unknown, status = 200) => new Response(JSON.stringify(body), {
  status, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
});

Deno.serve(async (req: Request) => {
  if (req.method !== "POST") return respond({ error: "POST required" }, 405);
  const token = req.headers.get("Authorization")?.replace(/^Bearer /, "") ?? "";
  if (!/^[0-9a-f]{64}$/.test(token)) return respond({ error: "Unauthorized" }, 401);
  try {
    const raw = await req.text();
    if (raw.length > 2048) return respond({ error: "Request too large" }, 413);
    let body;
    try { body = JSON.parse(raw); } catch { return respond({ error: "Invalid JSON" }, 400); }
    if (!body || typeof body !== "object") return respond({ error: "Invalid JSON" }, 400);
    const bytes = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(token));
    const hash = Array.from(new Uint8Array(bytes), b => b.toString(16).padStart(2, "0")).join("");
    // La clave privilegiada sólo existe en el entorno del servidor Supabase.
    const client = createClient(Deno.env.get("SUPABASE_URL")!,
      Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!,
      { auth: { persistSession: false, autoRefreshToken: false } });
    const { data: grant, error: grantError } = await client.from("training_access_grants")
      .select("dataset_id,scope,expires_at,active").eq("token_sha256", hash).maybeSingle();
    if (grantError) return respond({ error: "Access check unavailable" }, 503);
    if (!grant?.active || Date.parse(grant.expires_at) <= Date.now())
      return respond({ error: "Unauthorized" }, 401);
    const { data: dataset, error: datasetError } = await client.from("training_datasets")
      .select("id,status,archive_sha256,summary").eq("id", grant.dataset_id).single();
    if (datasetError) return respond({ error: "Dataset unavailable" }, 503);

    if (body.op === "upload") {
      if (grant.scope !== "upload" || dataset.status !== "staging")
        return respond({ error: "Forbidden" }, 403);
      if (typeof body.path !== "string") return respond({ error: "Missing path" }, 400);
      const { data: artifact, error } = await client.from("training_artifacts")
        .select("object_path,byte_size,sha256,mime_type,verified_at")
        .eq("dataset_id", dataset.id).eq("object_path", body.path).maybeSingle();
      if (error || !artifact || artifact.verified_at) return respond({ error: "Not allowed" }, 403);
      const { data, error: signError } = await client.storage.from(bucket)
        .createSignedUploadUrl(artifact.object_path, { upsert: false });
      if (signError) return respond({ error: "Signing failed" }, 502);
      return respond({ signed_url: data.signedUrl, path: artifact.object_path,
        bytes: artifact.byte_size, sha256: artifact.sha256, mime_type: artifact.mime_type });
    }
    if (body.op === "download") {
      if (grant.scope !== "read" || dataset.status !== "ready")
        return respond({ error: "Forbidden" }, 403);
      const { data: artifacts, error } = await client.from("training_artifacts")
        .select("object_path,byte_size,sha256,kind,part_index,verified_at")
        .eq("dataset_id", dataset.id).order("part_index", { ascending: true });
      if (error || !artifacts?.length || artifacts.some(a => !a.verified_at))
        return respond({ error: "Dataset not verified" }, 503);
      const files = [];
      for (const a of artifacts) {
        const { data, error: signError } = await client.storage.from(bucket)
          .createSignedUrl(a.object_path, 600);
        if (signError) return respond({ error: "Signing failed" }, 502);
        files.push({ path: a.object_path, bytes: a.byte_size, sha256: a.sha256,
          kind: a.kind, part: a.part_index, signed_url: data.signedUrl });
      }
      return respond({ dataset: dataset.id, archive_sha256: dataset.archive_sha256,
        summary: dataset.summary, files });
    }
    return respond({ error: "Unknown operation" }, 400);
  } catch {
    // No registrar tokens, URLs firmadas ni datos de peticiones.
    return respond({ error: "Request failed" }, 500);
  }
});
