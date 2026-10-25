import assert from "node:assert/strict";
import test from "node:test";
import { headersFor, jsonOf } from "../src/main/integrations/llm/json-call.js";

test("streamed answers are read from their text deltas", async () => {
  const { sseEvents, jsonOfText } = await import("../src/main/integrations/llm/json-call.js");
  const frames =
    'event: content_block_delta\ndata: {"type":"content_block_delta","delta":{"type":"text_delta","text":"{\\"a\\":"}}\n\n' +
    'event: content_block_delta\ndata: {"type":"content_block_delta","delta":{"type":"text_delta","text":"1}"}}\n\nevent: ping\ndata: {"ty';
  const { events, rest } = sseEvents(frames);
  assert.equal(events.length, 2);
  assert.equal(rest, 'event: ping\ndata: {"ty');
  assert.deepEqual(jsonOfText(events.map((e) => e.delta.text).join("")), { a: 1 });
});

test("an answer cut off at the token limit keeps its complete items", async () => {
  const { jsonOfText } = await import("../src/main/integrations/llm/json-call.js");
  const cut = '{"posts":[{"url":"https://a.com/1","text":"he said \\"hi\\" {ok}"},{"url":"https://a.com/2","text":"tw';
  assert.deepEqual(jsonOfText(cut, { cutOff: true }), {
    posts: [{ url: "https://a.com/1", text: 'he said "hi" {ok}' }],
  });
  assert.deepEqual(jsonOfText('{"posts":[]}', { cutOff: true }), { posts: [] });
  assert.throws(() => jsonOfText(cut), SyntaxError);
});

test("gateway calls send a bearer token and the meelu headers", () => {
  const headers = headersFor({
    apiKey: "mk_1",
    headers: { "x-meelu-purpose": "page_review", "x-meelu-site": "site_1" },
  });
  assert.equal(headers.authorization, "Bearer mk_1");
  assert.equal(headers["x-meelu-purpose"], "page_review");
  assert.equal(headers["x-api-key"], undefined);
});

test("own key calls go straight to Anthropic with x-api-key", () => {
  const headers = headersFor({ ownKey: true, apiKey: "sk-ant", headers: {} });
  assert.equal(headers["x-api-key"], "sk-ant");
  assert.equal(headers.authorization, undefined);
  assert.equal(headers["anthropic-version"], "2023-06-01");
});

test("the JSON object is read out of the text blocks", () => {
  const payload = { content: [{ type: "text", text: 'Sure:\n{"results":[]}\n' }] };
  assert.deepEqual(jsonOf(payload), { results: [] });
  assert.throws(() => jsonOf({ content: [] }), /no JSON object/);
});
