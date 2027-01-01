'use strict';

const {build} = require('../package.json');
const {notarize} = require('@electron/notarize');

// This config is only used by the protected main-branch distribution job.
module.exports = () => {
  for (const key of ['CSC_LINK', 'CSC_KEY_PASSWORD', 'APPLE_ID', 'APPLE_APP_SPECIFIC_PASSWORD', 'APPLE_TEAM_ID']) {
    if (!process.env[key]?.trim()) throw new Error('Missing macOS release secret ' + key);
  }
  const mac = {...build.mac, type: 'distribution', hardenedRuntime: true, notarize: true};
  delete mac.identity; // Let electron-builder select Developer ID instead of the local "-" identity.
  return {
    ...build, mac, forceCodeSigning: true, dmg: {sign: true},
    // electron-builder notarizes the app before packaging. Staple the outer image too.
    async afterAllArtifactBuild({artifactPaths}) {
      const images = artifactPaths.filter(file => file.endsWith('.dmg'));
      if (images.length !== 1) throw new Error('Expected one signed macOS disk image');
      await notarize({
        appPath: images[0], appleId: process.env.APPLE_ID,
        appleIdPassword: process.env.APPLE_APP_SPECIFIC_PASSWORD, teamId: process.env.APPLE_TEAM_ID,
      });
      return [];
    },
  };
};
