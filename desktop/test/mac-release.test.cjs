'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const release = require('../scripts/mac-release.cjs');
const {build} = require('../package.json');

test('distribution never falls back to a local identity or silently skips notarization', () => {
  // Node runs each test file in a separate process. No actual signing or uploads here.
  const keys = ['CSC_LINK', 'CSC_KEY_PASSWORD', 'APPLE_ID', 'APPLE_APP_SPECIFIC_PASSWORD', 'APPLE_TEAM_ID'];
  for (const key of keys) process.env[key] = 'fixture';
  for (const key of keys) {
    delete process.env[key];
    assert.throws(release, new RegExp(key));
    process.env[key] = 'fixture';
  }
  const config = release();
  assert.equal(config.forceCodeSigning, true);
  assert.equal(config.mac.identity, undefined);
  assert.equal(config.mac.hardenedRuntime, true);
  assert.equal(config.mac.notarize, true);
  assert.equal(config.dmg.sign, true);
  assert.equal(build.mac.identity, '-');
});
