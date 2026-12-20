// Run with: npm test  (Node's built-in test runner; no extra dependency)
import assert from 'node:assert/strict'
import { afterEach, test } from 'node:test'
import { ApiError, request } from './client.ts'

const realFetch = globalThis.fetch
afterEach(() => {
  globalThis.fetch = realFetch
})

function respond(status: number, body: string, contentType = 'application/json') {
  globalThis.fetch = async () => new Response(body, { status, headers: { 'Content-Type': contentType } })
}

test('returns parsed JSON on success and prefixes /api', async () => {
  let calledWith = ''
  globalThis.fetch = async (url) => {
    calledWith = String(url)
    return new Response('{"id":1}', { status: 200 })
  }
  assert.deepEqual(await request('/parcels/1'), { id: 1 })
  assert.equal(calledWith, '/api/parcels/1')
})

test('turns the API error envelope into ApiError', async () => {
  respond(409, '{"error":{"code":"INVALID_STATUS_TRANSITION","message":"Cannot change"}}')
  await assert.rejects(request('/parcels/1/status'), (e: unknown) => {
    assert.ok(e instanceof ApiError)
    assert.equal(e.status, 409)
    assert.equal(e.code, 'INVALID_STATUS_TRANSITION')
    assert.equal(e.message, 'Cannot change')
    return true
  })
})

test('keeps validation details', async () => {
  respond(422, '{"error":{"code":"VALIDATION_ERROR","message":"Invalid","details":[{"field":"body.sender_name","message":"too short"}]}}')
  await assert.rejects(request('/parcels'), (e: ApiError) => e.details[0]?.field === 'body.sender_name')
})

test('network failure becomes NETWORK_ERROR', async () => {
  globalThis.fetch = async () => {
    throw new TypeError('Failed to fetch')
  }
  await assert.rejects(request('/parcels'), (e: ApiError) => e.code === 'NETWORK_ERROR' && e.status === 0)
})

test('proxy error page without envelope (502) becomes SERVER_UNAVAILABLE', async () => {
  respond(502, '<html>Bad Gateway</html>', 'text/html')
  await assert.rejects(request('/parcels'), (e: ApiError) => e.code === 'SERVER_UNAVAILABLE' && e.status === 502)
})

test('other non-JSON errors become HTTP_ERROR', async () => {
  respond(500, 'Internal Server Error', 'text/plain')
  await assert.rejects(request('/parcels'), (e: ApiError) => e.code === 'HTTP_ERROR' && e.status === 500)
})
