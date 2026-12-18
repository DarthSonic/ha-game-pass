# Third-party code

## hls.js 1.7.5

- `hls.min.js` is `dist/hls.min.mjs` from the npm package
  [hls.js 1.7.5](https://www.npmjs.com/package/hls.js/v/1.7.5) ([video-dev/hls.js](https://github.com/video-dev/hls.js)),
  with its content unchanged. SHA-256: `64d469ad9bb075166d42348a6b71e41239835bbb0c30af7e47ec492203adb849`.
  It is saved as `.js` because servers send that ending as JavaScript, which an ES module needs; some
  send `.mjs` as plain text.
- License: Apache License 2.0, see `LICENSE.hls.js`.
- Why: Microsoft's trailers are HLS streams with fMP4 parts and a separate audio track. Chromium-based
  browsers and the Android Companion app cannot play them on their own. The full build is needed: the
  light build leaves out alternate audio.
- To update: save `dist/hls.min.mjs` of the new version as `hls.min.js`, and change the version in
  `HLS_URL` in `../xbox-game-pass-strategy.js`, in `tests/test_frontend.py` and in this file.
