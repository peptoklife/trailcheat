# The Trailcheat app

The website's own files in a native shell (Capacitor), for iPhone and iPad first. The website stays the one source: `copy-site.mjs` copies it into `www/`, and nothing there is edited or committed.

| Where | What |
|---|---|
| `web/` | what the page finds different in the app: files for saved areas, location, track, links |
| `native/kit` | the parts that need no screen, in Swift: recorder, files, position on a PDF, cutting a PDF into pictures. `swift test` runs on a Mac |
| `native/ios` | the bridge to the page, and the PDF viewer |
| `ios/` | the Xcode project (made by Capacitor; `Info.plist`, the privacy file, icon and launch picture are ours) |
| `test/fake-phone.cjs` | stands in for the phone. Its answers are the contract: keep it and the native part the same |

- Build: `npm ci --ignore-scripts`, `npm run ios`, then `ios/App/App.xcodeproj` in Xcode 27.
- Test: `node copy-site.mjs`, `node test/app.test.cjs`, `node test/site.test.cjs` (the website must stay as it is), `swift test` in `native/kit`.
- `.github/workflows/app.yml` builds for the simulator on the branch `apps` and takes pictures on an iPhone and an iPad. No secrets, no signing.
- Privacy: location, tracks and PDF files stay on the device. No analytics, no outside kits. Never add a server to `AreaFiles.hosts` without its entry in `tools/sources.py`.
