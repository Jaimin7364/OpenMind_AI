export const runtime = "nodejs";

const MAX_BODY_BYTES = 16 * 1024;
const MAX_UPSTREAM_BYTES = 64 * 1024;
const MAX_QUESTION_LENGTH = 2000;
const UPSTREAM_TIMEOUT_MS = 60_000;

class RequestValidationError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

function errorResponse(message: string, status: number): Response {
  return Response.json(
    { error: message },
    { status, headers: { "Cache-Control": "no-store" } },
  );
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

async function readUpstreamJson(response: Response): Promise<unknown> {
  const contentLength = Number(response.headers.get("content-length"));
  if (Number.isFinite(contentLength) && contentLength > MAX_UPSTREAM_BYTES) {
    throw new Error("The answer service response exceeded the size limit.");
  }
  if (!response.body) {
    throw new Error("The answer service returned an empty response.");
  }

  const reader = response.body.getReader();
  const chunks: Uint8Array[] = [];
  let totalBytes = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      totalBytes += value.byteLength;
      if (totalBytes > MAX_UPSTREAM_BYTES) {
        await reader.cancel();
        throw new Error("The answer service response exceeded the size limit.");
      }
      chunks.push(value);
    }
  } finally {
    reader.releaseLock();
  }

  const bytes = new Uint8Array(totalBytes);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
}

async function readQuestion(request: Request): Promise<string> {
  const contentType = request.headers.get("content-type") ?? "";
  if (!/^application\/json(?:\s*;|$)/i.test(contentType)) {
    throw new RequestValidationError("Expected an application/json body.", 415);
  }

  const contentLength = Number(request.headers.get("content-length"));
  if (Number.isFinite(contentLength) && contentLength > MAX_BODY_BYTES) {
    throw new RequestValidationError("Request body is too large.", 413);
  }
  if (!request.body) {
    throw new RequestValidationError("A question is required.", 400);
  }

  const reader = request.body.getReader();
  const chunks: Uint8Array[] = [];
  let totalBytes = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      totalBytes += value.byteLength;
      if (totalBytes > MAX_BODY_BYTES) {
        await reader.cancel();
        throw new RequestValidationError("Request body is too large.", 413);
      }
      chunks.push(value);
    }
  } finally {
    reader.releaseLock();
  }

  const bytes = new Uint8Array(totalBytes);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.byteLength;
  }

  let body: unknown;
  try {
    body = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
  } catch {
    throw new RequestValidationError("Request body must be valid JSON.", 400);
  }
  if (!isRecord(body)) {
    throw new RequestValidationError("Request body must be a JSON object.", 400);
  }

  const question = body.question;
  if (typeof question !== "string" || !question.trim()) {
    throw new RequestValidationError("A non-empty question is required.", 400);
  }
  if (question.trim().length > MAX_QUESTION_LENGTH) {
    throw new RequestValidationError(
      `Question must be at most ${MAX_QUESTION_LENGTH} characters.`,
      422,
    );
  }
  return question.trim();
}

function getBackendEndpoint(): URL {
  const configuredUrl = process.env.OPENMIND_API_URL ?? "http://127.0.0.1:8000";
  const endpoint = new URL(configuredUrl);
  if (
    !["http:", "https:"].includes(endpoint.protocol)
    || !endpoint.hostname
    || endpoint.username
    || endpoint.password
  ) {
    throw new Error("OPENMIND_API_URL must be an HTTP(S) URL without credentials.");
  }
  endpoint.pathname = "/api/ask";
  endpoint.search = "";
  endpoint.hash = "";
  return endpoint;
}

export async function POST(request: Request): Promise<Response> {
  let question: string;
  try {
    question = await readQuestion(request);
  } catch (error) {
    if (error instanceof RequestValidationError) {
      return errorResponse(error.message, error.status);
    }
    console.error("Could not read the ask request.", error);
    return errorResponse("Could not read the question.", 400);
  }

  let endpoint: URL;
  try {
    endpoint = getBackendEndpoint();
  } catch (error) {
    console.error("Invalid OpenMind backend configuration.", error);
    return errorResponse("The answer service is not configured correctly.", 500);
  }

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), UPSTREAM_TIMEOUT_MS);
  try {
    const upstream = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ question }),
      cache: "no-store",
      redirect: "error",
      signal: controller.signal,
    });

    if (!upstream.ok) {
      return errorResponse(
        upstream.status < 500
          ? "The answer service rejected the question."
          : "The answer service could not complete the request.",
        upstream.status < 500 ? upstream.status : 502,
      );
    }
    if (!upstream.headers.get("content-type")?.toLowerCase().includes("application/json")) {
      return errorResponse("The answer service returned an invalid response.", 502);
    }

    let responseBody: unknown;
    try {
      responseBody = await readUpstreamJson(upstream);
    } catch (error) {
      console.error("OpenMind backend returned an invalid response.", error);
      return errorResponse("The answer service returned an invalid response.", 502);
    }
    return Response.json(responseBody, {
      headers: { "Cache-Control": "no-store" },
    });
  } catch (error) {
    if (controller.signal.aborted) {
      return errorResponse("The answer service timed out. Please try again.", 504);
    }
    console.error("OpenMind backend request failed.", error);
    return errorResponse("The answer service is unavailable. Please try again.", 502);
  } finally {
    clearTimeout(timeout);
  }
}
