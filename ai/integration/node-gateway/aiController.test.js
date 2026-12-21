// Tests for aiController.js against a mock of the AI service. Run: node --test
import assert from "node:assert/strict";
import http from "node:http";
import { after, before, beforeEach, test } from "node:test";

import { _internal, chatWithAI, getChatResult } from "./aiController.js";

const JOB = "fc-01K8TESTTESTTESTTESTTESTTE";
const RESULT = {
  request_id: "r1",
  status: "success",
  intent: "doctor_search",
  language: "ar",
  content: { summary: "أنت تبحث عن طبيب قلب.", explanation: "شرح.", advice: [], red_flags: [], when_to_seek_care: null },
  medical: { symptoms: [], duration: null, urgency: "low", emergency: false },
  follow_up: { needed: false, questions: [] },
  specialty: { id: "cardiology", reason: null },
  recommended_doctors: [{ doctor_id: "d1", name: "Dr. Test", available: null }],
};
const EMERGENCY = {
  ...RESULT,
  intent: "medical_emergency",
  content: { summary: "اتصل بالطوارئ.", explanation: "رسالة سلامة.", advice: [], red_flags: [], when_to_seek_care: "فورًا." },
  medical: { symptoms: [], duration: null, urgency: "critical", emergency: true },
  specialty: null,
  recommended_doctors: [],
};

// --- mock AI service -----------------------------------------------------------
let server;
let script; // per-test behaviour
let seen; // requests received
let seenHeaders; // their headers

before(async () => {
  server = http.createServer((req, res) => {
    let raw = "";
    req.on("data", (chunk) => (raw += chunk));
    req.on("end", () => {
      seenHeaders.push(req.headers);
      seen.push({ method: req.method, url: req.url, auth: req.headers.authorization, body: raw ? JSON.parse(raw) : null });
      const [status, body, type = "application/json"] = script(req);
      res.writeHead(status, { "Content-Type": type });
      res.end(typeof body === "string" ? body : JSON.stringify(body));
    });
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
});
after(() => server.close());

beforeEach(() => {
  seen = [];
  seenHeaders = [];
  process.env.DEVORA_AI_URL = `http://127.0.0.1:${server.address().port}/`;
  process.env.DEVORA_AI_TOKEN = "test-token";
  process.env.DEVORA_AI_WAIT_MS = "0";
});

// --- minimal Express-like req/res --------------------------------------------------
function fakeRes() {
  return {
    statusCode: null,
    body: null,
    status(code) {
      this.statusCode = code;
      return this;
    },
    json(payload) {
      this.body = payload;
      return this;
    },
  };
}
const post = async (body) => {
  const res = fakeRes();
  await chatWithAI({ body }, res);
  return res;
};
const getResult = async (jobId) => {
  const res = fakeRes();
  await getChatResult({ params: { jobId } }, res);
  return res;
};

// --- POST /api/ai/chat -----------------------------------------------------------
test("emergency is answered inline with a plain-text reply", async () => {
  script = () => [200, { status: "complete", job_id: null, result: EMERGENCY }];
  const res = await post({ message: "دراعي منمل ومش قادر أتكلم دلوقتي" });
  assert.equal(res.statusCode, 200);
  assert.equal(res.body.status, "complete");
  assert.equal(res.body.ai.medical.emergency, true);
  assert.equal(res.body.reply, "اتصل بالطوارئ.\n\nفورًا.");
  assert.equal(seen.length, 1);
  assert.equal(seen[0].url, "/chat/async");
});

test("sends the bearer token and only known fields; drops coordinates", async () => {
  script = () => [202, { status: "pending", job_id: JOB, request_id: "r1" }];
  await post({
    message: "  عايز دكتور قلب  ",
    request_id: "r1",
    user_id: "should-not-be-forwarded",
    location: { city: "Cairo", latitude: 30.04, longitude: 31.23 },
    extra: "dropped",
  });
  assert.equal(seen[0].auth, "Bearer test-token");
  assert.deepEqual(seen[0].body, { message: "عايز دكتور قلب", request_id: "r1", location: { city: "Cairo" } });
});

test("returns pending with a job id when the answer is not ready in time", async () => {
  script = () => [202, { status: "pending", job_id: JOB }];
  const res = await post({ message: "عايز دكتور قلب" });
  assert.equal(res.statusCode, 202);
  assert.deepEqual(res.body, { success: true, status: "pending", job_id: JOB, reply: "جاري تحليل رسالتك، يرجى الانتظار قليلًا." });
});

test("waits for the answer when it is ready within the budget", async () => {
  process.env.DEVORA_AI_WAIT_MS = "5000";
  let polls = 0;
  script = (req) => {
    if (req.method === "POST") return [202, { status: "pending", job_id: JOB }];
    polls += 1;
    return polls < 2 ? [202, { status: "pending", job_id: JOB }] : [200, { status: "complete", job_id: JOB, result: RESULT }];
  };
  const res = await post({ message: "عايز دكتور قلب" });
  assert.equal(res.statusCode, 200);
  assert.equal(res.body.ai.specialty.id, "cardiology");
  assert.equal(res.body.reply, "أنت تبحث عن طبيب قلب.\n\nشرح.");
});

for (const body of [{}, { message: "" }, { message: "   " }, { message: 42 }, { message: "x".repeat(5001) }]) {
  test(`rejects invalid message ${JSON.stringify(body).slice(0, 30)} without calling the AI`, async () => {
    script = () => [500, "unused"];
    const res = await post(body);
    assert.equal(res.statusCode, 400);
    assert.deepEqual(res.body, { success: false, message: "Please enter a message" });
    assert.equal(seen.length, 0);
  });
}

test("rejects malformed history", async () => {
  script = () => [500, "unused"];
  const res = await post({ message: "hi", history: [{ role: "system", content: "x" }] });
  assert.equal(res.statusCode, 400);
  assert.equal(seen.length, 0);
});

test("a plain-text 500 from Modal (preemption) becomes a fixed 503", async () => {
  script = () => [500, "modal-http: internal error: function was terminated by signal\n", "text/plain"];
  const res = await post({ message: "عايز دكتور قلب" });
  assert.equal(res.statusCode, 503);
  assert.deepEqual(res.body, { success: false, message: "AI service is temporarily unavailable" });
});

test("a wrong token at the AI never leaks to the client", async () => {
  script = () => [401, { detail: { code: "UNAUTHORIZED", message: "Missing or invalid bearer token." } }];
  const res = await post({ message: "عايز دكتور قلب" });
  assert.equal(res.statusCode, 503);
  assert.ok(!JSON.stringify(res.body).includes("token"));
});

test("missing configuration fails closed", async () => {
  delete process.env.DEVORA_AI_TOKEN;
  script = () => [200, "unused"];
  const res = await post({ message: "عايز دكتور قلب" });
  assert.equal(res.statusCode, 503);
  assert.equal(seen.length, 0);
});

test("never logs the user's message", async () => {
  script = () => [500, "boom", "text/plain"];
  const logged = [];
  const original = console.error;
  console.error = (...args) => logged.push(args.join(" "));
  try {
    await post({ message: "رقمي 01012345678 وعندي صداع" });
  } finally {
    console.error = original;
  }
  assert.ok(logged.length > 0);
  for (const line of logged) {
    assert.ok(!line.includes("01012345678"));
    assert.ok(!line.includes("صداع"));
  }
});

// --- GET /api/ai/chat/:jobId -------------------------------------------------------
test("result: complete", async () => {
  script = () => [200, { status: "complete", job_id: JOB, result: RESULT }];
  const res = await getResult(JOB);
  assert.equal(res.statusCode, 200);
  assert.equal(res.body.ai.recommended_doctors[0].available, null);
  assert.equal(seen[0].url, `/chat/async/${JOB}`);
});

test("result: still pending", async () => {
  script = () => [202, { status: "pending", job_id: JOB }];
  const res = await getResult(JOB);
  assert.equal(res.statusCode, 202);
  assert.equal(res.body.status, "pending");
});

test("result: expired job", async () => {
  script = () => [404, { detail: { code: "JOB_NOT_FOUND" } }];
  const res = await getResult(JOB);
  assert.equal(res.statusCode, 404);
});

test("result: malformed job id never reaches the AI", async () => {
  script = () => [200, "unused"];
  for (const jobId of ["abc", "../../etc", "fc-", ""]) {
    const res = await getResult(jobId);
    assert.equal(res.statusCode, 404);
  }
  assert.equal(seen.length, 0);
});

test("result: model error becomes a fixed 503", async () => {
  script = () => [504, { status: "error", job_id: JOB, error: { code: "MODEL_TIMEOUT", message: "x" } }];
  const res = await getResult(JOB);
  assert.equal(res.statusCode, 503);
  assert.deepEqual(res.body, { success: false, message: "AI service is temporarily unavailable" });
});

test("buildReply ignores missing fields", () => {
  assert.equal(_internal.buildReply({}), "");
  assert.equal(_internal.buildReply({ content: { summary: "s" }, medical: { emergency: false } }), "s");
});

// --- per-user isolation ---------------------------------------------------------------
test("authenticated user: sends an HMAC owner, never the raw user id", async () => {
  script = () => [202, { status: "pending", job_id: JOB }];
  const res = fakeRes();
  await chatWithAI({ body: { message: "عايز دكتور قلب" }, user: { _id: "user-123" } }, res);
  const owner = seenHeaders[0]["x-devora-owner"];
  assert.match(owner, /^[0-9a-f]{64}$/);
  assert.ok(!owner.includes("user-123"));
  assert.ok(!JSON.stringify(seen[0].body).includes("user-123"));
});

test("different users get different owner values; the same user the same", () => {
  const cfg = { token: "test-token" };
  const a1 = _internal.ownerFor({ user: { _id: "a" } }, cfg);
  const a2 = _internal.ownerFor({ user: { id: "a" } }, cfg);
  const b = _internal.ownerFor({ user: { _id: "b" } }, cfg);
  assert.equal(a1, a2);
  assert.notEqual(a1, b);
  assert.equal(_internal.ownerFor({}, cfg), null);
});

test("anonymous request sends no owner header", async () => {
  script = () => [202, { status: "pending", job_id: JOB }];
  await post({ message: "عايز دكتور قلب" });
  assert.equal(seenHeaders[0]["x-devora-owner"], undefined);
});

test("result polling sends the same owner as the start", async () => {
  script = () => [202, { status: "pending", job_id: JOB }];
  const res = fakeRes();
  await getChatResult({ params: { jobId: JOB }, user: { _id: "user-123" } }, res);
  const expected = _internal.ownerFor({ user: { _id: "user-123" } }, { token: "test-token" });
  assert.equal(seenHeaders[0]["x-devora-owner"], expected);
});

test("a full AI queue (503) becomes the fixed unavailable message", async () => {
  script = () => [503, { detail: { code: "MODEL_UNAVAILABLE", message: "x" } }];
  const res = await post({ message: "عايز دكتور قلب" });
  assert.equal(res.statusCode, 503);
  assert.deepEqual(res.body, { success: false, message: "AI service is temporarily unavailable" });
});

// --- Both async paths: immediate completion (job_id null) vs. a pending job ----------
test("an immediate completion (job_id null) is returned without polling, even with a wait budget", async () => {
  process.env.DEVORA_AI_WAIT_MS = "5000";
  script = () => [200, { status: "complete", job_id: null, result: EMERGENCY }];
  const res = await post({ message: "عندي ألم في الصدر من الصبح" });
  assert.equal(res.statusCode, 200);
  assert.equal(res.body.status, "complete");
  assert.equal(res.body.ai.intent, "medical_emergency");
  assert.deepEqual(res.body.ai.recommended_doctors, []);
  assert.equal(res.body.job_id, undefined);
  assert.equal(seen.length, 1); // no GET /chat/async/null
});

test("a job that fails while waiting becomes a fixed 503", async () => {
  process.env.DEVORA_AI_WAIT_MS = "5000";
  script = (req) =>
    req.method === "POST"
      ? [202, { status: "pending", job_id: JOB }]
      : [504, { detail: { code: "MODEL_TIMEOUT", message: "x" } }];
  const res = await post({ message: "عايز دكتور قلب" });
  assert.equal(res.statusCode, 503);
  assert.deepEqual(res.body, { success: false, message: "AI service is temporarily unavailable" });
});

test("an unreachable AI service becomes a fixed 503", async () => {
  process.env.DEVORA_AI_URL = "http://127.0.0.1:1";
  const res = await post({ message: "عايز دكتور قلب" });
  assert.equal(res.statusCode, 503);
  assert.deepEqual(res.body, { success: false, message: "AI service is temporarily unavailable" });
});

test("result: a wrong token at the AI becomes a fixed 503, not 'expired'", async () => {
  script = () => [401, { detail: { code: "UNAUTHORIZED", message: "Missing or invalid bearer token." } }];
  const res = await getResult(JOB);
  assert.equal(res.statusCode, 503);
  assert.ok(!JSON.stringify(res.body).includes("token"));
});
