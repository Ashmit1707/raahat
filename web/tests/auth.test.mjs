import assert from 'node:assert/strict'
import { test } from 'node:test'
import { coordinatorReturn, cognitoConfig, isCoordinator, isOAuthCallback } from '../src/auth/policy.ts'

test('returns only to known protected hash routes', () => {
  for (const route of ['#dashboard', '#handover', '#coordinator']) assert.equal(coordinatorReturn(route), route)
  for (const route of ['#home', 'https://attacker.example', '//attacker.example', '#dashboard?next=evil', null, { route: '#handover' }]) {
    assert.equal(coordinatorReturn(route), '#dashboard')
  }
})

test('recognizes OAuth callback query, including failed callbacks', () => {
  assert.equal(isOAuthCallback('?code=abc&state=def'), true)
  assert.equal(isOAuthCallback('?error=access_denied'), true)
  assert.equal(isOAuthCallback('?state=abc'), false)
})

test('requires an unexpired ID token with exact coordinator group membership', () => {
  const profile = { token_use: 'id', exp: 101, 'cognito:groups': ['coordinators'] }
  assert.equal(isCoordinator(profile, 100), true)
  assert.equal(isCoordinator(profile, 101), false)
  assert.equal(isCoordinator({ ...profile, token_use: 'access' }, 100), false)
  assert.equal(isCoordinator({ ...profile, 'cognito:groups': 'coordinators' }, 100), false)
  assert.equal(isCoordinator({ ...profile, 'cognito:groups': ['coordinator'] }, 100), false)
  assert.equal(isCoordinator({}, 100), false)
})

test('missing or inconsistent public settings fail closed', () => {
  const issuer = 'https://cognito-idp.ap-south-1.amazonaws.com/ap-south-1_ABC123'
  const client = 'abcdefghijklmnopqrstuvwxyz'
  const domain = 'https://raahat.auth.ap-south-1.amazoncognito.com'
  assert.deepEqual(cognitoConfig(issuer, client, domain), { issuer, clientId: client, domain })
  assert.equal(cognitoConfig('', client, domain), null)
  assert.equal(cognitoConfig(issuer, client, 'https://attacker.example'), null)
  assert.equal(cognitoConfig(issuer, '', domain), null)
  assert.equal(cognitoConfig(issuer, client, domain.replace('ap-south-1', 'us-east-1')), null)
})
